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
    id: int
    name: str
    monitor: str


@dataclass(frozen=True, slots=True)
class Window:
    address: str
    workspace: str
    workspace_id: int
    program: str
    title: str
    pid: int
    floating: bool
    fullscreen: bool
    focused: bool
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
        Workspace(item.number("id"), item.text("name"), item.text("monitor"))
        for item in hyprland.objects("workspaces")
    ]
    return sorted(workspaces, key=lambda workspace: workspace.id)


def read_windows(hyprland: Hyprland) -> list[Window]:
    """By workspace, the last used first."""
    active = hyprland.single("activewindow")
    focused = active.text("address") if active else None
    windows = [_window(item, focused) for item in hyprland.objects("clients")]
    return sorted(
        windows,
        key=lambda window: (window.workspace_id, window.focus_order < 0, window.focus_order),
    )


def _window(item: Fields, focused: str | None) -> Window:
    workspace = item.inner("workspace")
    return Window(
        address=item.text("address"),
        workspace=workspace.text("name"),
        workspace_id=workspace.number("id"),
        program=item.text("class"),
        title=item.text("title"),
        pid=item.number("pid"),
        floating=item.flag("floating"),
        fullscreen=item.number("fullscreen") > 0,
        focused=item.text("address") == focused,
        focus_order=item.number("focusHistoryID"),
    )


def read_config_errors(hyprland: Hyprland) -> Sequence[str]:
    # Without errors, Hyprland answers with one empty text.
    return [error for error in hyprland.texts("configerrors") if error.strip()]
