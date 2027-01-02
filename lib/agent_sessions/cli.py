"""Start or continue a session of a coding agent: choose it from one list.

Every installed agent is in the list, with its sessions, the last used first.
Type to filter by title, folder or agent. A session opens in its own folder, a
new one in the current folder.
"""

import argparse
import os
import re
import signal
import sys
from collections.abc import Sequence
from pathlib import Path

from agent_sessions import catalog, preview
from agent_sessions.adapters import ADAPTERS
from agent_sessions.launch import launch
from agent_sessions.picker import Choice, pick
from agent_sessions.session import Adapter, AgentError
from terminal import text

_ID = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_-]*")
_BY_NAME = {adapter.name: adapter for adapter in ADAPTERS}


def main(arguments: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="agent-sessions",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"Agents: {', '.join(_BY_NAME)}. Exit status: 0 opened, 1 error or nothing chosen.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--preview",
        nargs=2,
        metavar=("AGENT", "TRANSCRIPT"),
        help="print the end of a session and exit; the list uses it",
    )
    options = parser.parse_args(arguments)
    try:
        if options.preview:
            return _preview(*options.preview)
        return _pick()
    except AgentError as err:
        print(f"agent-sessions: {text.block(str(err))}", file=sys.stderr)
        return 1


def _preview(agent: str, transcript: str) -> int:
    if agent not in _BY_NAME:
        raise AgentError(f"unknown agent {agent}, known: {', '.join(_BY_NAME)}")
    # End quietly when the reader leaves, as fzf does when the selection moves.
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    if not transcript:
        print(f"Start {agent} in {Path.cwd()}")
        return 0
    for part in preview.render(_BY_NAME[agent].turns(transcript)):
        print(part)
    return 0


def _pick() -> int:
    installed = [adapter for adapter in ADAPTERS if adapter.installed()]
    if not installed:
        raise AgentError(f"none of these is installed: {', '.join(_BY_NAME)}")
    program = str(Path(sys.argv[0]).absolute())
    choice = pick(
        [adapter.name for adapter in installed], catalog.read(installed), [program, "--preview"]
    )
    if choice is None:
        return 1
    adapter = _BY_NAME[choice.agent]
    command, folder = _command(adapter, choice)
    launch(command, folder, choice.place, adapter.variables, os.environ)
    return 0


def _command(adapter: Adapter, choice: Choice) -> tuple[list[str], str]:
    session = choice.session
    if session is None:
        return adapter.new(), str(Path.cwd())
    if not _ID.fullmatch(session.id):
        raise AgentError(f"not the id of a session: {session.id}")  # an option, for example
    if _is_running(adapter, session.id):
        raise AgentError(f"already open in another terminal: {session.title or session.id}")
    return adapter.resume(session.id), session.cwd


def _is_running(adapter: Adapter, session_id: str) -> bool:
    # Asked again, since the list can have been open for a while.
    try:
        return session_id in adapter.running()
    except AgentError:
        return False  # the header of the list already said that this is unknown
