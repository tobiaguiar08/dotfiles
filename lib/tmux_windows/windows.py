"""Let the user choose a window with fzf."""

import os
import shlex
import subprocess
from collections.abc import Sequence
from pathlib import Path

from terminal import text
from tmux_windows.servers import Client, TmuxError, Window

_KEYS = "Enter = go there   Alt-J/K, Ctrl-F/B = scroll the preview   ● = this window"
_WIDTH = 24  # longer names stay whole, so that a search finds all of them
_NO_MATCH, _CANCELLED = 1, 130


def arrange(windows: Sequence[Window], own: Path | None) -> list[Window]:
    """The windows of this server first, then the last active first."""
    return sorted(windows, key=lambda window: (window.socket != own, -window.activity))


def pick(
    windows: Sequence[Window],
    server_names: dict[Path, str],
    here: tuple[Path, Client] | None,
    notes: Sequence[str],
    preview: Sequence[str],
) -> Window | None:
    """`preview` is the command that prints a window, given its socket and target."""
    current = (here[0], here[1].session, here[1].window) if here else None
    table = [
        [
            "●" if (window.socket, window.session, window.id) == current else " ",
            *([server_names[window.socket]] if len(server_names) > 1 else []),
            f"{window.session_name}:{window.index}",
            window.name,
            window.program,
            _short(window.folder),
        ]
        for window in windows
    ]
    rows = [
        "\t".join((str(number), text.line(str(window.socket)), window.target, shown))
        for number, (window, shown) in enumerate(zip(windows, _align(table), strict=True))
    ]
    answer = _fzf(rows, "\n".join([*map(text.line, notes), _KEYS]), preview)
    return None if answer is None else windows[int(answer.split("\t", 1)[0])]


def _short(folder: str) -> str:
    home = str(Path.home())
    return f"~{folder.removeprefix(home)}" if f"{folder}/".startswith(f"{home}/") else folder


def _align(table: Sequence[Sequence[str]]) -> list[str]:
    safe = [[text.line(cell) for cell in row] for row in table]
    widths = [min(_WIDTH, max(map(len, column))) for column in zip(*safe, strict=True)]
    return [
        "  ".join(cell.ljust(width) for cell, width in zip(row, widths, strict=True)).rstrip()
        for row in safe
    ]


def _fzf(rows: Sequence[str], header: str, preview: Sequence[str]) -> str | None:
    command = [
        "fzf",
        "--delimiter=\t",
        "--with-nth=4",
        "--no-multi",
        "--exact",  # else the letters of a name also match spread over a folder
        "--tiebreak=index",  # keeps the order in a search
        "--bind=alt-j:preview-down,alt-k:preview-up,ctrl-f:preview-page-down,ctrl-b:preview-page-up",
        "--height=100%",
        "--layout=reverse",
        "--prompt=window > ",
        f"--header={header}",
        "--preview-window=down,60%,border-top,follow",
        # fzf quotes the fields.
        f"--preview={shlex.join(preview)} {{2}} {{3}}",
    ]
    try:
        # It runs the preview with $SHELL, and sh starts faster than zsh.
        result = subprocess.run(
            command,
            input="\n".join(rows),
            stdout=subprocess.PIPE,
            text=True,
            check=False,
            env={**os.environ, "SHELL": "/bin/sh"},
        )
    except FileNotFoundError as err:
        raise TmuxError("fzf is not installed") from err
    if result.returncode in (_NO_MATCH, _CANCELLED):
        return None
    if result.returncode != 0:
        raise TmuxError(f"fzf failed with exit status {result.returncode}")
    return result.stdout
