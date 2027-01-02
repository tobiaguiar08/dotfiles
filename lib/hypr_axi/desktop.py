"""The parts of Hyprland's answers that the commands use."""

from collections.abc import Sequence
from dataclasses import dataclass

from hypr_axi.connection import Fields, Hyprland


@dataclass(frozen=True, slots=True)
class Monitor:
    name: str
    # In the units of window positions, as the user sees it after rotation.
    x: int
    y: int
    width: float
    height: float
    # Pixels for each of these units.
    scale: float
    workspace: str
    workspace_key: str
    special_workspace: str
    focused: bool
    powered: bool
    disabled: bool

    @property
    def visible(self) -> str:
        """A special workspace covers the normal one."""
        return self.special_workspace or self.workspace

    @property
    def visible_key(self) -> str:
        return self.special_workspace or self.workspace_key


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
    # False for a tab behind another one, for example.
    visible: bool
    position: tuple[int, int]
    size: tuple[int, int]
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
    workspace = item.inner("activeWorkspace")
    scale = item.decimal("scale")
    sides = item.number("width"), item.number("height")
    # Odd numbers are the quarter turns.
    width, height = reversed(sides) if item.number("transform") % 2 else sides
    return Monitor(
        name=item.text("name"),
        x=item.number("x"),
        y=item.number("y"),
        width=width / scale,
        height=height / scale,
        scale=scale,
        workspace=workspace.text("name"),
        workspace_key=workspace.text("address"),
        special_workspace=item.inner("specialWorkspace").text("name"),
        focused=item.flag("focused"),
        powered=item.flag("dpmsStatus"),
        disabled=item.flag("disabled"),
    )


# An animation without settings of its own takes those of the next one.
_SWITCH_ANIMATIONS = (
    ("workspacesIn", "workspaces", "global"),
    ("workspacesOut", "workspaces", "global"),
    ("specialWorkspaceIn", "specialWorkspace", "workspaces", "global"),
    ("specialWorkspaceOut", "specialWorkspace", "workspaces", "global"),
    ("windowsMove", "windows", "global"),
)


def read_switch_seconds(hyprland: Hyprland) -> float:
    """How long the longest animation takes that a switch of workspaces can start."""
    speeds = {
        item.text("name"): item.decimal("speed") if item.flag("enabled") else 0.0
        for item in hyprland.objects_of_first_list("animations")
        if item.flag("overridden")
    }
    used = [
        next((speeds[name] for name in names if name in speeds), 0.0)
        for names in _SWITCH_ANIMATIONS
    ]
    # Hyprland counts in tenths of a second.
    return max(used) / 10


def read_workspaces(hyprland: Hyprland) -> list[Workspace]:
    workspaces = [
        Workspace(item.text("address"), item.text("name"), item.text("monitor"))
        for item in hyprland.objects("workspaces")
    ]
    return sorted(workspaces, key=lambda workspace: _by_number(workspace.key))


def workspace_key(text: str, workspaces: Sequence[Workspace]) -> str | None:
    """A workspace by its name or number. The name counts first."""
    named = {workspace.name: workspace.key for workspace in workspaces}
    return named.get(text) or next((item.key for item in workspaces if item.key == text), None)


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
        visible=item.flag("visible"),
        position=item.pair("at"),
        size=item.pair("size"),
        focused=item.text("address") == focused,
        group=item.texts("grouped"),
        focus_order=item.number("focusHistoryID"),
    )
