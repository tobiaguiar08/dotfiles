"""The parts of Hyprland's answers that the commands use."""

from collections.abc import Sequence
from dataclasses import dataclass

from hypr_axi.connection import Fields, Hyprland


@dataclass(frozen=True, slots=True)
class Monitor:
    name: str
    x: int
    workspace: str
    special_workspace: str
    focused: bool
    powered: bool
    disabled: bool


@dataclass(frozen=True, slots=True)
class Workspace:
    # The number as text, or the name of one without a number. A numbered one can
    # have another name.
    key: str
    name: str
    monitor: str


@dataclass(frozen=True, slots=True)
class Window:
    address: str
    workspace: str
    workspace_key: str
    program: str
    title: str
    pid: int
    floating: bool
    fullscreen: bool
    focused: bool
    # The addresses of its tabs, when it is one of several in the same place.
    group: Sequence[str]
    # 0 had the focus last, also when an empty workspace has it now. Negative: never.
    focus_order: int


def read_monitors(hyprland: Hyprland) -> list[Monitor]:
    """From left to right, also those that are switched off."""
    monitors = [_monitor(item) for item in hyprland.objects("monitors all")]
    return sorted(monitors, key=lambda monitor: monitor.x)


def _monitor(item: Fields) -> Monitor:
    return Monitor(
        name=item.text("name"),
        x=item.number("x"),
        workspace=item.inner("activeWorkspace").text("name"),
        special_workspace=item.inner("specialWorkspace").text("name"),
        focused=item.flag("focused"),
        powered=item.flag("dpmsStatus"),
        disabled=item.flag("disabled"),
    )


def read_workspaces(hyprland: Hyprland) -> list[Workspace]:
    workspaces = [
        Workspace(item.text("address"), item.text("name"), item.text("monitor"))
        for item in hyprland.objects("workspaces")
    ]
    return sorted(workspaces, key=lambda workspace: _by_number(workspace.key))


def _by_number(key: str) -> tuple[bool, int, str]:
    """Those without a number last."""
    return (False, int(key), "") if key.isdecimal() else (True, 0, key)


def read_windows(hyprland: Hyprland) -> list[Window]:
    """By workspace, the last used first."""
    active = hyprland.single("activewindow")
    focused = active.text("address") if active else None
    windows = [_window(item, focused) for item in hyprland.objects("clients")]
    return sorted(
        windows,
        key=lambda window: (
            _by_number(window.workspace_key),
            window.focus_order < 0,
            window.focus_order,
        ),
    )


def _window(item: Fields, focused: str | None) -> Window:
    workspace = item.inner("workspace")
    return Window(
        address=item.text("address"),
        workspace=workspace.text("name"),
        workspace_key=workspace.text("address"),
        program=item.text("class"),
        title=item.text("title"),
        pid=item.number("pid"),
        floating=item.flag("floating"),
        fullscreen=item.number("fullscreen") > 0,
        focused=item.text("address") == focused,
        group=item.texts("grouped"),
        focus_order=item.number("focusHistoryID"),
    )
