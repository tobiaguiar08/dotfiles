"""Turn instances into the documents that the commands print."""

from collections import Counter
from collections.abc import Iterable, Sequence
from pathlib import Path

from axi.command import CommandError, select, shorten
from axi.toon import Document, Row
from nvim_axi.check import Checked
from nvim_axi.instances import Found, Instance
from nvim_axi.server import Buffer, Diagnostic, Severity

INSTANCE_FIELDS = ("target", "current_file", "clients", "open_files", "errors", "warnings")
INSTANCE_EXTRA = ("cwd", "pane", "pid", "nested")
DIAGNOSTIC_FIELDS = ("target", "location", "severity", "message")
DIAGNOSTIC_EXTRA = ("source", "code")

_NO_PROOF = "nothing was reported for the text nvim has loaded, which does not prove it is correct"


def home(found: Found, extra: Sequence[str]) -> Document:
    rows = [_instance_row(instance) for instance in found.instances]
    hints = [
        "Run `nvim-axi diagnostics <target>` for the problems, all instances without a target",
        "Run `nvim-axi check <target>` after an edit on disk, for fresh problems",
        "Run `nvim-axi lsp <target>` for the language server of each file",
    ]
    total = len(rows) + len(found.unreadable)
    count = f"{total} nvim instances running"
    if found.unreadable:
        count = f"{len(rows)} of {total} running nvim instances answered"
    return {
        "count": count,
        "instances": select(rows, (*INSTANCE_FIELDS, *extra)),
        **_not_seen(found),
        **({"help": hints} if rows else {}),
    }


def _instance_row(instance: Instance) -> Row:
    place, state = instance.place, instance.state
    severities = Counter(item.severity for item in state.diagnostics)
    current = next((buffer for buffer in state.buffers if buffer.current), None)
    return {
        "target": place.target,
        "current_file": _shown(current.path) if current else "none",
        "clients": _names(current.clients) if current else "none",
        "open_files": len(state.buffers),
        "errors": severities[Severity.ERROR],
        "warnings": severities[Severity.WARN],
        "cwd": state.cwd,
        "pane": place.panes[0].id if place.panes else "none",
        "pid": place.pid,
        "nested": place.nested,
    }


def diagnostics(
    found: Found,
    *,
    file: str | None,
    least: Severity,
    limit: int,
    full: bool,
    extra: Sequence[str],
    proven: bool = False,
) -> Document:
    path = _resolve(file) if file else None
    buffers = [
        (instance, buffer)
        for instance in found.instances
        for buffer in instance.state.buffers
        if _is_file(buffer.path, path)
    ]
    items = [
        (instance, item)
        for instance in found.instances
        for item in instance.state.diagnostics
        if _is_file(item.path, path)
    ]
    if path and not buffers and not items:
        raise CommandError(
            f"{file} is not open in nvim, so its problems are unknown",
            ["Run `nvim-axi lsp` for the open files", *found.doubts],
        )
    wanted = [(instance, item) for instance, item in items if item.severity <= least]
    wanted.sort(key=lambda pair: (pair[1].severity, pair[1].path, pair[1].line, pair[1].column))
    shown = wanted[:limit]
    rows = [_diagnostic_row(instance, item, full=full) for instance, item in shown]
    severities = Counter(item.severity for _, item in items)
    hints = []
    if len(shown) < len(wanted):
        hints.append(f"Add `--limit {len(wanted)}` to see all of them")
    if len(wanted) < len(items):
        hints.append("Add `--severity hint` to see every severity")
    if not full and any(shorten(item.message) != item.message for _, item in shown):
        hints.append("Add `--full` to see the complete messages")
    if any(buffer.differs_from_disk() for _, buffer in buffers):
        hints.append("Run `nvim-axi check <target>` to read changed files again")
    return {
        "count": f"{len(shown)} of {len(items)} diagnostics",
        "open_files": len(buffers),
        "total": ", ".join(f"{severities[level]} {level.name.lower()}" for level in Severity),
        "diagnostics": select(rows, (*DIAGNOSTIC_FIELDS, *extra)),
        **({} if items or proven else {"note": _NO_PROOF}),
        **_unreliable(buffers),
        **_not_seen(found),
        **({"help": hints} if hints else {}),
    }


def open_numbers(instance: Instance, file: str | None) -> list[int]:
    path = _resolve(file) if file else None
    numbers = [item.number for item in instance.state.buffers if _is_file(item.path, path)]
    if not numbers:
        raise CommandError(
            f"{file or 'no file'} is {'not ' if file else ''}open in {instance.place.target}",
            ["Run `nvim-axi lsp` for the open files"],
        )
    return numbers


def unconfirmed(checked: Checked) -> Document:
    rows: list[Row] = [
        {"file": _shown(item.path), "client": item.client, "reason": item.reason}
        for item in checked.unconfirmed
    ]
    return {"confirmed": checked.confirmed, "unconfirmed": rows}


def _diagnostic_row(instance: Instance, item: Diagnostic, *, full: bool) -> Row:
    return {
        "target": instance.place.target,
        "location": f"{_shown(item.path)}:{item.line}:{item.column}",
        "severity": item.severity.name.lower(),
        "message": item.message if full else shorten(item.message),
        "source": item.source,
        "code": item.code,
    }


def _unreliable(buffers: Sequence[tuple[Instance, Buffer]]) -> Document:
    """Files for which a short or empty list does not mean they are fine."""
    groups = {
        "no_language_server": [buffer for _, buffer in buffers if not buffer.clients],
        "unsaved_in_nvim": [buffer for _, buffer in buffers if buffer.modified],
        "changed_on_disk_not_reloaded": [
            buffer for _, buffer in buffers if buffer.differs_from_disk()
        ],
    }
    return {
        name: list(dict.fromkeys(_shown(buffer.path) for buffer in group))
        for name, group in groups.items()
        if group
    }


def lsp(found: Found) -> Document:
    files: list[Row] = [
        {
            "target": instance.place.target,
            "file": _shown(buffer.path),
            "filetype": buffer.filetype or "none",
            "clients": _names(buffer.clients) if buffer.loaded else "not loaded yet",
        }
        for instance in found.instances
        for buffer in instance.state.buffers
    ]
    clients: list[Row] = [
        {"target": instance.place.target, "client": client.name, "root": client.root or "none"}
        for instance in found.instances
        for client in instance.state.clients
    ]
    served = sum(bool(buffer.clients) for item in found.instances for buffer in item.state.buffers)
    return {
        "count": f"{served} of {len(files)} open files have a language server",
        "files": files,
        "clients": clients,
        **_not_seen(found),
    }


def _not_seen(found: Found) -> Document:
    unreadable: list[Row] = [
        {"target": item.place.target, "reason": item.reason} for item in found.unreadable
    ]
    return {
        **({"unreadable": unreadable} if unreadable else {}),
        **({"panes": found.lookup_problem} if found.lookup_problem else {}),
        **({"stale_sockets": found.stale_sockets} if found.stale_sockets else {}),
    }


def _names(names: Iterable[str]) -> str:
    return " ".join(sorted(set(names))) or "none"


def _is_file(path: str, wanted: Path | None) -> bool:
    return wanted is None or (path != "" and Path(path).resolve() == wanted)


def _resolve(file: str) -> Path:
    try:
        return Path(file).resolve()
    except FileNotFoundError as err:
        raise CommandError(
            "the current directory no longer exists", ["Give --file an absolute path"]
        ) from err


def _shown(path: str) -> str:
    """Relative to the caller when below it, so that it can be opened as is."""
    if not path:
        return "unnamed"
    try:
        here = Path.cwd()
    except FileNotFoundError:
        return path
    return str(Path(path).relative_to(here)) if Path(path).is_relative_to(here) else path
