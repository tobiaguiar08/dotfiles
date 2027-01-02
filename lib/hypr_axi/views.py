"""Turn the state of the desktop into the documents that the commands print."""

from collections import Counter
from collections.abc import Sequence

from axi.command import UsageError, select, shorten
from axi.toon import Document, Row
from hypr_axi.binds import Bind, Combination, require_known_key
from hypr_axi.desktop import Monitor, Window, Workspace, workspace_key
from hypr_axi.doctor import Problem
from hypr_axi.shot import Shot

WINDOW_FIELDS = ("address", "workspace", "class", "title", "focused")
WINDOW_EXTRA = ("pid", "floating", "fullscreen")
BIND_FIELDS = ("key", "label")
BIND_EXTRA = ("submap", "works_when_locked", "dispatcher")

# The workspaces that have a key. They exist for Hyprland only while in use.
_NUMBERED = [str(number) for number in range(1, 10)]


def home(
    monitors: Sequence[Monitor],
    workspaces: Sequence[Workspace],
    windows: Sequence[Window],
    config_errors: Sequence[str],
) -> Document:
    counts = Counter(window.workspace_key for window in windows)
    monitor_rows: list[Row] = [
        {
            "monitor": monitor.name,
            "state": _state(monitor),
            "visible_workspace": "none" if monitor.disabled else monitor.visible,
            "focused": monitor.focused,
        }
        for monitor in monitors
    ]
    workspace_rows: list[Row] = [
        {
            "workspace": workspace.name,
            "monitor": workspace.monitor,
            "windows": counts[workspace.key],
        }
        for workspace in workspaces
    ]
    return {
        "count": f"{len(monitors)} monitors, {len(windows)} windows",
        "monitors": monitor_rows,
        "workspaces": workspace_rows,
        "config_errors": config_errors,
        "help": [
            "Run `hypr-axi doctor` for the problems of the desktop and how to correct them",
            "Run `hypr-axi windows --workspace <workspace>` for the windows, all without a flag",
            "Run `hypr-axi binds --key ALT+B` to see what a key does, or if it is free",
        ],
    }


def _state(monitor: Monitor) -> str:
    if monitor.disabled:
        return "disabled"
    return "on" if monitor.powered else "asleep"


def windows(
    found: Sequence[Window],
    workspaces: Sequence[Workspace],
    *,
    workspace: str | None,
    full: bool,
    extra: Sequence[str],
) -> Document:
    wanted = None if workspace is None else _workspace_key(workspace, workspaces)
    shown = [window for window in found if wanted in (None, window.workspace_key)]
    rows = [_window_row(window, full=full) for window in shown]
    return {
        "count": f"{len(shown)} of {len(found)} windows",
        "windows": select(rows, (*WINDOW_FIELDS, *extra)),
    }


def _workspace_key(text: str, workspaces: Sequence[Workspace]) -> str:
    key = workspace_key(text, workspaces)
    if key:
        return key
    if text in _NUMBERED:
        return text
    known = dict.fromkeys([*_NUMBERED, *(workspace.name for workspace in workspaces)])
    raise UsageError(f"no workspace {text!r}", [f"workspaces: {', '.join(known)}"])


def _window_row(window: Window, *, full: bool) -> Row:
    return {
        "address": window.address,
        "workspace": window.workspace,
        "class": window.program if full else shorten(window.program),
        "title": window.title if full else shorten(window.title),
        "focused": window.focused,
        "pid": window.pid,
        "floating": window.floating,
        "fullscreen": window.fullscreen,
    }


def binds(
    found: Sequence[Bind], *, key: Combination | None, full: bool, extra: Sequence[str]
) -> Document:
    shown, note = (found, {}) if key is None else _lookup(found, key)
    # A binding of a submap does nothing outside it.
    submap = ["submap"] if any(bind.submap for bind in shown) else []
    fields = dict.fromkeys((*BIND_FIELDS, *submap, *extra))
    return {
        "count": f"{len(shown)} of {len(found)} key bindings",
        "binds": select([_bind_row(bind, full=full) for bind in shown], list(fields)),
        **note,
    }


def _lookup(found: Sequence[Bind], key: Combination) -> tuple[Sequence[Bind], Document]:
    require_known_key(key, found)
    exact = [bind for bind in found if bind.combination.matches(key)]
    if exact:
        return exact, {}
    possible = [bind for bind in found if bind.may_match(key)]
    if possible:
        return possible, {"note": f"bound by key code or for any key, which can include {key}"}
    return [], {"note": f"{key} has no binding in Hyprland"}


def _bind_row(bind: Bind, *, full: bool) -> Row:
    return {
        "key": str(bind.combination),
        "label": bind.label if full else shorten(bind.label),
        "submap": bind.submap or "none",
        "works_when_locked": bind.locked,
        "dispatcher": bind.dispatcher,
    }


def doctor(problems: Sequence[Problem]) -> Document:
    rows: list[Row] = [
        {"area": item.area, "problem": item.problem, "fix": item.fix} for item in problems
    ]
    return {"count": f"{len(rows)} problems", "problems": rows}


def shot(taken: Shot) -> Document:
    rows: list[Row] = [
        {
            "address": window.address,
            "class": shorten(window.program),
            "title": shorten(window.title),
            "area": _area(window, taken.monitor),
        }
        for window in taken.windows
    ]
    return {
        "image": str(taken.image),
        "monitor": taken.monitor.name,
        "workspace": taken.monitor.visible,
        "windows": rows,
    }


def _area(window: Window, monitor: Monitor) -> str:
    """Where the window is in the image, as width x height + left + top."""
    left, top = window.position[0] - monitor.x, window.position[1] - monitor.y
    width, height, left, top = (
        round(length * monitor.scale) for length in (*window.size, left, top)
    )
    return f"{width}x{height}{left:+}{top:+}"
