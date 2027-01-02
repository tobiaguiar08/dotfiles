"""Let the user choose with fzf."""

import os
import shlex
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from agent_sessions import text
from agent_sessions.catalog import Catalog
from agent_sessions.launch import Place
from agent_sessions.session import AgentError, Session

_PLACES = {"": Place.HERE, "ctrl-t": Place.WINDOW, "ctrl-v": Place.SPLIT}
_KEYS = """\
Enter = open here   Ctrl-T = new tmux window   Ctrl-V = tmux split
Alt-J/K, Ctrl-F/B = scroll the preview   ● = already open"""
_TITLE_WIDTH = 60
_NO_MATCH, _CANCELLED = 1, 130


@dataclass(frozen=True, slots=True)
class Choice:
    agent: str
    session: Session | None  # None for a new one
    place: Place


def pick(agents: Sequence[str], catalog: Catalog, preview: Sequence[str]) -> Choice | None:
    """`preview` is the command that prints a session, given its agent and transcript."""
    entries: list[tuple[str, Session | None]] = [(agent, None) for agent in agents]
    entries += [(session.agent, session) for session in catalog.sessions]
    now = datetime.now().astimezone()
    rows = [
        "\t".join((str(number), agent, text.line(session.transcript) if session else "", shown))
        for number, (agent, session) in enumerate(entries)
        for shown in [_row(agent, session, catalog, now)]
    ]
    answer = _fzf(rows, "\n".join([*map(text.line, catalog.problems), _KEYS]), preview)
    if answer is None:
        return None
    key, row = answer
    agent, session = entries[int(row.split("\t", 1)[0])]
    return Choice(agent, session, _PLACES[key])


def _row(agent: str, session: Session | None, catalog: Catalog, now: datetime) -> str:
    if session is None:
        return f"  new  {agent:<7} start a new session in this folder"
    mark = "●" if (agent, session.id) in catalog.running else " "
    title = text.line(session.title) or "(no title)"
    if len(title) > _TITLE_WIDTH:
        title = title[: _TITLE_WIDTH - 1] + "…"
    folder = text.line(session.cwd.replace(str(Path.home()), "~", 1))
    return f"{mark} {_age(now, session.updated):>3}  {agent:<7} {title:<{_TITLE_WIDTH}}  {folder}"


def _age(now: datetime, then: datetime) -> str:
    minutes = max(0, int((now - then).total_seconds() // 60))
    if minutes < 60:
        return f"{minutes}m"
    if minutes < 24 * 60:
        return f"{minutes // 60}h"
    return f"{minutes // (24 * 60)}d"


def _fzf(rows: Sequence[str], header: str, preview: Sequence[str]) -> tuple[str, str] | None:
    command = [
        "fzf",
        "--delimiter=\t",
        "--with-nth=4",
        "--no-multi",
        "--exact",  # else the letters of an agent's name also match spread over a title
        "--tiebreak=index",  # the last used first, also in a search
        "--expect=ctrl-t,ctrl-v",
        "--bind=alt-j:preview-down,alt-k:preview-up,ctrl-f:preview-page-down,ctrl-b:preview-page-up",
        "--height=85%",
        "--layout=reverse",
        "--border",
        "--prompt=agent > ",
        f"--header={header}",
        "--preview-window=down,55%,border-top,wrap,follow",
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
        raise AgentError("fzf is not installed") from err
    if result.returncode in (_NO_MATCH, _CANCELLED):
        return None
    if result.returncode != 0:
        raise AgentError(f"fzf failed with exit status {result.returncode}")
    key, row = result.stdout.splitlines()[:2]
    return key, row
