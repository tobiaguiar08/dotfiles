"""Save a picture of a workspace. Only what a monitor shows can be captured."""

import os
import subprocess
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from axi.command import CommandError
from axi.stopping import cleaned_up
from hypr_axi.connection import Hyprland
from hypr_axi.desktop import (
    Monitor,
    Window,
    read_monitors,
    read_switch_seconds,
    read_windows,
    read_workspaces,
    workspace_key,
)

_TIMEOUT = 15
# For the first and the last frame around an animation.
_MARGIN = 0.2


@dataclass(frozen=True, slots=True)
class Shot:
    image: Path
    monitor: Monitor
    windows: Sequence[Window]


def take(hyprland: Hyprland, workspace: str | None) -> Shot:
    """Without a workspace, take the one that has the focus."""
    monitor = _showing(hyprland, workspace)
    # One file for each monitor: this directory is in memory. It belongs to the
    # session and only this user can read it.
    image = hyprland.path.parent / f"hypr-axi-{monitor.name}.png"
    unfinished = image.with_suffix(f".{os.getpid()}.png")
    # Hyprland reports a workspace as shown when it starts to slide in.
    time.sleep(read_switch_seconds(hyprland) + _MARGIN)
    with cleaned_up():
        try:
            _capture(hyprland, monitor, unfinished)
            windows = [item for item in read_windows(hyprland) if _is_on(item, monitor)]
            now = _showing(hyprland, workspace)
            if (now.name, now.visible_key) != (monitor.name, monitor.visible_key):
                raise CommandError("the workspace changed meanwhile", ["Run it again"])
            unfinished.chmod(0o600)
            unfinished.replace(image)
        except OSError as err:
            raise CommandError(f"cannot save the picture: {err}") from err
        finally:
            unfinished.unlink(missing_ok=True)
    return Shot(image, monitor, windows)


def _is_on(window: Window, monitor: Monitor) -> bool:
    left, top = window.position[0] - monitor.x, window.position[1] - monitor.y
    width, height = window.size
    return (
        window.workspace_key == monitor.visible_key
        and window.visible
        and -width < left < monitor.width
        and -height < top < monitor.height
    )


def _showing(hyprland: Hyprland, workspace: str | None) -> Monitor:
    locked = hyprland.single("locked")
    if locked is None or locked.flag("locked"):
        raise CommandError("the screen is locked, a picture would show only that")
    key = None if workspace is None else workspace_key(workspace, read_workspaces(hyprland))
    monitors = [monitor for monitor in read_monitors(hyprland) if not monitor.disabled]
    for monitor in monitors:
        if workspace is None:
            found = monitor.focused
        else:
            found = key in (monitor.workspace_key, monitor.visible_key)
        if not found:
            continue
        if key == monitor.workspace_key != monitor.visible_key:
            raise CommandError(f"{monitor.special_workspace} covers workspace {workspace}")
        if not monitor.powered:
            raise CommandError(f"{monitor.name} is asleep, so there is nothing to capture")
        return monitor
    visible = ", ".join(monitor.visible for monitor in monitors)
    raise CommandError(
        f"no monitor shows workspace {workspace}" if workspace else "no monitor has the focus",
        [f"visible now: {visible}", "Run `hypr-axi focus --workspace <N>` to show another one"],
    )


def _capture(hyprland: Hyprland, monitor: Monitor, image: Path) -> None:
    environment = {
        **os.environ,
        "XDG_RUNTIME_DIR": str(hyprland.runtime),
        "WAYLAND_DISPLAY": hyprland.display(),
    }
    # By default grim never goes below a scale of 1, unlike the areas.
    command = ["grim", "-s", str(monitor.scale), "-o", monitor.name, str(image)]
    try:
        result = subprocess.run(
            command,
            env=environment,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=_TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as err:
        raise CommandError(f"cannot capture {monitor.name}: {err}") from err
    if result.returncode != 0 or not image.exists():
        raise CommandError(f"cannot capture {monitor.name}: {result.stderr.strip() or 'no image'}")
