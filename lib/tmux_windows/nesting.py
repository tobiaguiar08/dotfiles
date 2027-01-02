"""Which servers show a terminal. Going to one of them would show it inside itself."""

from collections.abc import Iterable, Sequence
from pathlib import Path

from tmux_windows.servers import Client, Server


def enclosing(pid: int, servers: Sequence[Server]) -> set[Path]:
    """The servers with a pane that holds the process, directly or through another server."""
    seen: set[tuple[Path, str]] = set()  # a session can already show itself
    waiting = [pid]
    while waiting:
        above = ancestors(waiting.pop())
        for server in servers:
            for session in _sessions(above, server):
                if (server.socket, session) not in seen:
                    seen.add((server.socket, session))
                    waiting += [client.pid for client in _clients(server, [session])]
    return {socket for socket, _ in seen}


def viewers(pid: int, server: Server) -> list[Client]:
    """The terminals that can show the pane of this process."""
    return _clients(server, _sessions(ancestors(pid), server))


def ancestors(pid: int) -> set[int]:
    """The process, its parent and so on."""
    found: set[int] = set()
    while pid > 0:
        found.add(pid)
        try:
            # The name before the last ")" can hold anything.
            status = Path(f"/proc/{pid}/stat").read_text(errors="replace").rpartition(")")[2]
        except OSError:
            break  # it ended
        pid = int(status.split()[1])
    return found


def _sessions(pids: set[int], server: Server) -> set[str]:
    return {session for pid, session in server.panes if pid in pids}


def _clients(server: Server, sessions: Iterable[str]) -> list[Client]:
    return [client for client in server.clients if client.session in sessions]
