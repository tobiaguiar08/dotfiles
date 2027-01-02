"""Ask the tmux servers of this user."""

import os
import stat
import subprocess
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

_LIMIT = 1  # seconds


def one_line(name: str) -> str:
    """A format for a text from outside, which can hold what separates the fields and rows."""
    return f"#{{s/[\t\n]/ /:{name}}}"


_CLIENT = "#{client_pid}\t#{client_activity}\t#{session_id}\t#{window_id}\t#{client_name}"
_PANE = "#{pane_pid}\t#{session_id}"
_WINDOW = "\t".join(
    (
        "#{session_id}\t#{window_id}\t#{window_index}\t#{window_activity}",
        one_line("session_name"),
        one_line("window_name"),
        one_line("pane_current_command"),
        one_line("pane_current_path"),
    )
)


class TmuxError(Exception):
    """tmux did not do what was asked. The text is for the user."""


class NotRunning(TmuxError):
    """The socket is there, the server is not."""


@dataclass(frozen=True, slots=True)
class Window:
    socket: Path
    session: str  # an id, as `id`: names can change or mean something to tmux
    id: str
    index: int
    activity: int
    session_name: str
    name: str
    program: str
    folder: str

    @property
    def target(self) -> str:
        return f"{self.session}:{self.id}"


@dataclass(frozen=True, slots=True)
class Client:
    """A terminal that shows a session."""

    pid: int
    activity: int
    session: str
    window: str
    name: str


@dataclass(frozen=True, slots=True)
class Server:
    socket: Path
    windows: list[Window]
    panes: list[tuple[int, str]]  # first process, and a session that holds the pane
    clients: list[Client]


@dataclass(slots=True)
class Servers:
    running: list[Server] = field(default_factory=list)
    problems: dict[Path, str] = field(default_factory=dict)


def folder(env: Mapping[str, str]) -> Path:
    return Path(env.get("TMUX_TMPDIR") or "/tmp").resolve() / f"tmux-{os.getuid()}"


def own(env: Mapping[str, str]) -> Path | None:
    """The socket of the server that this process runs in."""
    variable = env.get("TMUX")
    return Path(variable.rsplit(",", 2)[0]).resolve() if variable else None


def read(env: Mapping[str, str]) -> Servers:
    """What one server cannot tell does not hide the others."""
    sockets = _sockets(folder(env))
    # Trusted wherever it is, since this process already runs in it.
    here = own(env)
    if here:
        sockets.add(here)
    servers = Servers()
    with ThreadPoolExecutor() as pool:
        answers = {socket: pool.submit(_server, socket) for socket in sorted(sockets)}
        for socket, answer in answers.items():
            try:
                servers.running.append(answer.result())
            except NotRunning:
                continue  # tmux leaves its socket behind
            except TmuxError as err:
                servers.problems[socket] = str(err)
    return servers


def _sockets(directory: Path) -> set[Path]:
    """Refuses a directory that is not private to this user, as tmux does without -S.

    The server behind a socket decides what the terminal shows and runs.
    """
    try:
        status = directory.lstat()
    except FileNotFoundError:
        return set()
    private = status.st_uid == os.getuid() and status.st_mode & stat.S_IRWXO == 0
    if not (stat.S_ISDIR(status.st_mode) and private):
        raise TmuxError(f"the socket folder {directory} has unsafe permissions")
    return {path.resolve() for path in directory.iterdir() if path.is_socket()}


def command(socket: Path, *arguments: str) -> list[str]:
    # -N: never start a server, which would also load its plugins.
    # -u: names in UTF-8 in every locale.
    return ["tmux", "-N", "-u", "-S", str(socket), *arguments]


def ask(socket: Path, *arguments: str) -> str:
    try:
        result = subprocess.run(
            command(socket, *arguments),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=_LIMIT,
            check=False,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError as err:
        raise TmuxError("tmux is not installed") from err
    except subprocess.TimeoutExpired as err:
        raise TmuxError(f"tmux on {socket} does not answer") from err
    if result.returncode != 0:
        problem = result.stderr.strip()
        if problem.startswith("no server running") or "No such file" in problem:
            raise NotRunning(f"tmux on {socket} has ended")
        raise TmuxError(f"tmux on {socket}: {problem or 'failed without a message'}")
    return result.stdout.removesuffix("\n")


def _server(socket: Path) -> Server:
    return Server(
        socket,
        [
            Window(socket, session, name, int(index), int(activity), *shown)
            for session, name, index, activity, *shown in _rows(
                ask(socket, "list-windows", "-a", "-F", _WINDOW)
            )
        ],
        [(int(pid), name) for pid, name in _rows(ask(socket, "list-panes", "-a", "-F", _PANE))],
        [
            Client(int(pid), int(activity), *names)
            for pid, activity, *names in _rows(ask(socket, "list-clients", "-F", _CLIENT))
        ],
    )


def _rows(output: str) -> list[list[str]]:
    # Not splitlines, which also splits at characters that a name can hold.
    return [line.split("\t") for line in output.split("\n") if line]
