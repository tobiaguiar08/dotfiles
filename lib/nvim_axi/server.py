"""Find the sockets of the running nvim instances and read their state."""

import hashlib
import json
import os
import re
import socket
import subprocess
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
from typing import Any

from axi.command import CommandError

ANSWER_TIMEOUT = 3.0
_SOCKET_NAME = re.compile(r"nvim\.([0-9]+)\.[0-9]+")
QUERY = Path(__file__).with_name("query.lua").read_text(encoding="utf-8")


class Severity(IntEnum):
    ERROR = 1
    WARN = 2
    INFO = 3
    HINT = 4


@dataclass(frozen=True, slots=True)
class Buffer:
    number: int
    path: str
    filetype: str
    loaded: bool
    modified: bool
    digest: str
    current: bool
    clients: list[str]

    def differs_from_disk(self) -> bool:
        """Whether the file changed after nvim read it. False when unknown."""
        if not self.digest or self.modified:
            return False
        try:
            content = Path(self.path).read_bytes()
        except OSError:
            return False
        if self.digest == "blank":
            return content not in (b"", b"\n", b"\r\n", b"\r")
        return hashlib.sha256(content).hexdigest() != self.digest


@dataclass(frozen=True, slots=True)
class Client:
    name: str
    root: str


@dataclass(frozen=True, slots=True)
class Diagnostic:
    path: str
    line: int
    column: int
    severity: Severity
    message: str
    source: str
    code: str


@dataclass(frozen=True, slots=True)
class State:
    cwd: str
    tmux: str
    tmux_pane: str
    ui_pids: list[int]
    buffers: list[Buffer]
    clients: list[Client]
    diagnostics: list[Diagnostic]


@dataclass(frozen=True, slots=True)
class Server:
    pid: int
    socket: Path


class NoAnswer(Exception):
    """This instance cannot be read. The others still can."""


def find_servers() -> tuple[list[Server], int]:
    """Return the live instances, and how many sockets dead ones left behind."""
    directory = os.environ.get("XDG_RUNTIME_DIR")
    if not directory:
        raise CommandError("XDG_RUNTIME_DIR is not set, so the nvim sockets cannot be found")
    live: dict[int, Server] = {}
    stale = 0
    for path in sorted(Path(directory).glob("nvim.*")):
        name = _SOCKET_NAME.fullmatch(path.name)
        if not name:
            continue
        if _is_listening(path):
            # An instance can listen on several sockets.
            live.setdefault(int(name[1]), Server(int(name[1]), path))
        else:
            stale += 1
    return list(live.values()), stale


def _is_listening(path: Path) -> bool:
    with socket.socket(socket.AF_UNIX) as probe:
        probe.settimeout(ANSWER_TIMEOUT)
        try:
            probe.connect(str(path))
        except (ConnectionRefusedError, FileNotFoundError):
            return False
        except OSError:
            # Busy or not accessible is not dead: let the query report it.
            return True
    return True


def read_state(server: Server) -> State:
    reply = evaluate(server, QUERY, "{}")
    try:
        return parse_state(reply)
    except (ValueError, KeyError, TypeError) as err:
        raise NoAnswer("nvim sent a reply that cannot be read") from err


def evaluate(server: Server, source: str, argument: str) -> dict[str, Any]:
    """Run Lua that returns a JSON object. It sees `argument`, in Vim script, as `arg`."""
    quoted = source.replace("'", "''")
    expression = f"luaeval('(function(arg)\n{quoted}\nend)(_A)', {argument})"
    try:
        reply = subprocess.run(
            ["nvim", "--server", server.socket, "--remote-expr", expression],
            capture_output=True,
            timeout=ANSWER_TIMEOUT,
            check=True,
        )
    except FileNotFoundError as err:
        raise CommandError("nvim is not in PATH") from err
    except subprocess.TimeoutExpired as err:
        raise NoAnswer(f"no answer in {ANSWER_TIMEOUT:g} s, it may be waiting for a key") from err
    except subprocess.CalledProcessError as err:
        raise NoAnswer("nvim could not run the query") from err
    try:
        answer: dict[str, Any] = json.loads(reply.stdout.decode(errors="surrogateescape"))
    except ValueError as err:
        raise NoAnswer("nvim sent a reply that cannot be read") from err
    return answer


def parse_state(reply: dict[str, Any]) -> State:
    return State(
        cwd=reply["cwd"],
        tmux=reply["tmux"],
        tmux_pane=reply["tmux_pane"],
        ui_pids=reply["ui_pids"],
        buffers=[Buffer(**item) for item in reply["buffers"]],
        clients=[Client(**item) for item in reply["clients"]],
        diagnostics=[_diagnostic(item) for item in reply["diagnostics"]],
    )


def _diagnostic(item: dict[str, Any]) -> Diagnostic:
    fields: dict[str, Any] = {**item, "severity": Severity(item["severity"])}
    return Diagnostic(**fields)
