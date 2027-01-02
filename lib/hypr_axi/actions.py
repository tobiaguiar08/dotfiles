"""Change the focus or the place of a window, and check that it happened.

Hyprland answers "ok" also for a window that is gone, so the state afterwards
counts. Its dispatchers take Lua, so only checked addresses and numbers go in.
"""

import re

from axi.command import CommandError, UsageError
from axi.toon import Document
from hypr_axi.connection import Hyprland
from hypr_axi.desktop import Window, read_monitors, read_windows, read_workspaces
from hypr_axi.permission import Ask

_ADDRESS = re.compile(r"0x[0-9a-f]{1,16}")
_WORKSPACE = re.compile(r"[1-9]")


def checked_address(text: str) -> str:
    if not _ADDRESS.fullmatch(text):
        raise UsageError(
            f"{text!r} is not a window address such as 0x5c6691d620f0",
            ["Run `hypr-axi windows` for the addresses"],
        )
    return text


def checked_workspace(text: str) -> int:
    if not _WORKSPACE.fullmatch(text):
        raise UsageError(f"{text!r} is not a workspace from 1 to 9")
    return int(text)


def focus_window(hyprland: Hyprland, address: str, ask: Ask) -> Document:
    _require_lua(hyprland)
    window = _find(hyprland, address)
    if window.focused:
        return _done("already focused, nothing changed", window)
    with ask("An agent wants to focus a window", f"{window.program} on {window.workspace}"):
        _find_again(hyprland, window)
        hyprland.run(f"dispatch hl.dsp.focus({{ window = 'address:{address}' }})")
        window = _find_again(hyprland, window)
    if not window.focused:
        raise CommandError(f"Hyprland did not give the focus to {address}")
    return _done("focused", window)


def focus_workspace(hyprland: Hyprland, workspace: int, ask: Ask) -> Document:
    _require_lua(hyprland)
    if _focused_workspace(hyprland) == str(workspace):
        return {"result": "already focused, nothing changed", "workspace": str(workspace)}
    _refuse_if_covered(hyprland, workspace)
    with ask("An agent wants to show a workspace", f"Workspace {workspace}"):
        _refuse_if_covered(hyprland, workspace)
        hyprland.run(f"dispatch hl.dsp.focus({{ workspace = '{workspace}' }})")
        now = _focused_workspace(hyprland)
    if now != str(workspace):
        raise CommandError(f"Hyprland did not show workspace {workspace}")
    return {"result": "focused", "workspace": str(workspace)}


def move_window(hyprland: Hyprland, address: str, workspace: int, ask: Ask) -> Document:
    _require_lua(hyprland)
    window = _find(hyprland, address)
    if window.workspace_key == str(workspace):
        return _done("already there, nothing changed", window)
    if not _takes_the_focus_along(hyprland, window):
        return _move(hyprland, window, workspace)
    # The keys of the user would go to another window, or to one out of sight.
    with ask("An agent wants to move this window", f"{window.program} to {workspace}"):
        _find_again(hyprland, window)
        return _move(hyprland, window, workspace)


def _takes_the_focus_along(hyprland: Hyprland, window: Window) -> bool:
    """A group moves as a whole. The focus is read last, right before the move."""
    return any(
        other.focused and (other.address == window.address or other.address in window.group)
        for other in read_windows(hyprland)
    )


def _move(hyprland: Hyprland, window: Window, workspace: int) -> Document:
    # By default the focus follows the window.
    hyprland.run(
        f"dispatch hl.dsp.window.move({{ workspace = '{workspace}', "
        f"window = 'address:{window.address}', follow = false }})"
    )
    moved = _find_again(hyprland, window)
    if moved.workspace_key != str(workspace):
        raise CommandError(f"Hyprland did not move {window.address} to workspace {workspace}")
    return _done("moved", moved)


def _require_lua(hyprland: Hyprland) -> None:
    if hyprland.version() < (0, 55):
        raise CommandError("nothing changed, this needs Hyprland 0.55 or later")


def _find(hyprland: Hyprland, address: str) -> Window:
    for window in read_windows(hyprland):
        if window.address == address:
            return window
    raise CommandError(
        f"no window has the address {address}, it may have been closed",
        ["Run `hypr-axi windows` for the addresses"],
    )


def _find_again(hyprland: Hyprland, window: Window) -> Window:
    """Hyprland can give the address of a closed window to a new one."""
    found = _find(hyprland, window.address)
    if found.pid != window.pid:
        raise CommandError(f"{window.address} was closed and is another window now")
    return found


def _focused_workspace(hyprland: Hyprland) -> str | None:
    for monitor in read_monitors(hyprland):
        if monitor.focused:
            return monitor.special_workspace or monitor.workspace
    return None


def _refuse_if_covered(hyprland: Hyprland, workspace: int) -> None:
    """Hyprland would switch below a special workspace, which keeps the focus."""
    places = {item.key: item.monitor for item in read_workspaces(hyprland)}
    for monitor in read_monitors(hyprland):
        # A workspace that is not in use opens on the focused monitor.
        opens_here = places.get(str(workspace), monitor.name if monitor.focused else None)
        if monitor.special_workspace and opens_here == monitor.name:
            raise CommandError(
                f"nothing changed, {monitor.special_workspace} covers that monitor",
                ["The user can close it, by default with ALT+grave"],
            )


def _done(result: str, window: Window) -> Document:
    return {
        "result": result,
        "address": window.address,
        "workspace": window.workspace,
        "focused": window.focused,
    }
