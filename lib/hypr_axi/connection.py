"""Find the running Hyprland and ask it questions through its socket.

The socket answers as hyprctl does, which exits 0 for a request that failed.
"""

import json
import os
import socket
import struct
from dataclasses import dataclass
from pathlib import Path

from axi.command import CommandError

_TIMEOUT = 3.0
_SESSION = "HYPRLAND_INSTANCE_SIGNATURE"


class Fields:
    """One JSON object of an answer. A missing or changed field is an error.

    Hyprland changes its answers between releases. Skipping what is unknown
    would look like an empty desktop.
    """

    def __init__(self, request: str, values: object) -> None:
        self._request = request
        if not isinstance(values, dict):
            raise self._unknown("an entry that is not an object")
        self._values = values

    def text(self, name: str) -> str:
        value = self._values.get(name)
        if not isinstance(value, str):
            raise self._unknown(f"no text in {name!r}")
        return value

    def number(self, name: str) -> int:
        value = self._values.get(name)
        if not isinstance(value, int) or isinstance(value, bool):
            raise self._unknown(f"no whole number in {name!r}")
        return value

    def decimal(self, name: str) -> float:
        value = self._values.get(name)
        if not isinstance(value, int | float) or isinstance(value, bool):
            raise self._unknown(f"no number in {name!r}")
        return float(value)

    def pair(self, name: str) -> tuple[int, int]:
        match self._values.get(name):
            case [int(first), int(second)]:
                return first, second
        raise self._unknown(f"no pair of whole numbers in {name!r}")

    def flag(self, name: str) -> bool:
        value = self._values.get(name)
        if not isinstance(value, bool):
            raise self._unknown(f"no true or false in {name!r}")
        return value

    def texts(self, name: str) -> list[str]:
        value = self._values.get(name)
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise self._unknown(f"no list of texts in {name!r}")
        return value

    def inner(self, name: str) -> "Fields":
        return Fields(self._request, self._values.get(name))

    def _unknown(self, what: str) -> CommandError:
        return CommandError(
            f"cannot read the answer of Hyprland to {self._request!r}: {what}",
            ["Run `hyprctl version`: hypr-axi was written for 0.57"],
        )


@dataclass(frozen=True, slots=True)
class Hyprland:
    """`path` is that of its socket, $XDG_RUNTIME_DIR/hypr/<session>/.socket.sock."""

    path: Path

    @property
    def runtime(self) -> Path:
        return self.path.parents[2]

    def display(self) -> str:
        """Its WAYLAND_DISPLAY. That of the caller can be of another session."""
        try:
            _, name, *_ = (self.path.parent / "hyprland.lock").read_text().splitlines()
        except (OSError, ValueError) as err:
            raise CommandError(f"cannot find the display of Hyprland: {err}") from err
        return name

    def objects(self, request: str) -> list[Fields]:
        return [Fields(request, item) for item in self._list(request)]

    def objects_of_first_list(self, request: str) -> list[Fields]:
        """For an answer that is a list of lists."""
        first, *_ = self._list(request) or [None]
        if not isinstance(first, list):
            raise CommandError(f"Hyprland answered {request!r} without a list in the list")
        return [Fields(request, item) for item in first]

    def single(self, request: str) -> Fields | None:
        """None for the empty object, with which Hyprland says "there is none"."""
        answer = self._json(request)
        return None if answer == {} else Fields(request, answer)

    def texts(self, request: str) -> list[str]:
        items = self._list(request)
        texts = [item for item in items if isinstance(item, str)]
        if len(texts) < len(items):
            raise CommandError(f"Hyprland answered {request!r} with more than texts")
        return texts

    def run(self, command: str) -> None:
        try:
            answer = self._ask(command)
        except CommandError as err:
            raise CommandError(f"{err}, so it is unknown whether {command!r} took effect") from err
        if answer != "ok":
            raise CommandError(f"Hyprland refused {command!r}: {answer[:200] or 'no answer'}")

    def version(self) -> tuple[int, ...]:
        text = Fields("version", self._json("version")).text("version")
        try:
            return tuple(int(part) for part in text.split("."))
        except ValueError as err:
            raise CommandError(f"cannot read the Hyprland version {text!r}") from err

    def process(self) -> Path:
        """Its directory in /proc, asked from the kernel."""
        with self._open() as connection:
            size = struct.calcsize("3i")
            credentials = connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, size)
        pid, _, _ = struct.unpack("3i", credentials)
        return Path("/proc") / str(pid)

    def _list(self, request: str) -> list[object]:
        answer = self._json(request)
        if not isinstance(answer, list):
            raise CommandError(f"Hyprland answered {request!r} without a list")
        return answer

    def _json(self, request: str) -> object:
        answer = self._ask(f"j/{request}")
        try:
            parsed: object = json.loads(answer)
        except ValueError as err:
            shown = answer[:200] or "nothing"
            raise CommandError(f"Hyprland answered {request!r} with: {shown}") from err
        return parsed

    def _ask(self, request: str) -> str:
        answer = bytearray()
        try:
            with self._open() as connection:
                connection.sendall(request.encode())
                while part := connection.recv(65536):
                    answer += part
        except OSError as err:
            raise _failure(err) from err
        return answer.decode(errors="replace")

    def _open(self) -> socket.socket:
        connection = socket.socket(socket.AF_UNIX)
        connection.settimeout(_TIMEOUT)
        try:
            connection.connect(str(self.path))
        except OSError as err:
            connection.close()
            raise _failure(err) from err
        return connection


def _failure(err: OSError) -> CommandError:
    # BlockingIOError: a full queue of connections, as Hyprland hangs for longer.
    if isinstance(err, TimeoutError | BlockingIOError):
        return CommandError(f"Hyprland did not answer within {_TIMEOUT:.0f} s")
    return CommandError(f"the connection to Hyprland failed: {err.strerror}")


def connect(*, to_change: bool = False) -> Hyprland:
    """The session of the caller, or else the only one that runs.

    A tmux server keeps the variable of the session it was started in, which
    may have ended. Reading from the only other one is fine, changing is not.
    """
    runtime = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")
    paths = sorted(runtime.glob("hypr/*/.socket.sock"))
    running = {path.parent.name: path for path in paths if not _ended(path)}
    wanted = os.environ.get(_SESSION, "")
    own = running.get(wanted)
    if own:
        return Hyprland(own)
    if not running:
        raise CommandError(f"Hyprland is not running: nothing listens in {runtime}/hypr")
    if len(running) > 1:
        raise CommandError(
            f"{len(running)} Hyprland sessions are running, and {_SESSION} names none of them",
            [f"Put `{_SESSION}={name}` before the command" for name in running],
        )
    [(name, path)] = running.items()
    if wanted and to_change:
        raise CommandError(
            f"nothing changed: the session in {_SESSION} has ended, and another one runs",
            [f"Run it with `{_SESSION}={name}` if you mean that one"],
        )
    return Hyprland(path)


def _ended(path: Path) -> bool:
    """Whether nobody listens. One that hangs still runs, so none may answer for it."""
    with socket.socket(socket.AF_UNIX) as connection:
        connection.settimeout(_TIMEOUT)
        try:
            connection.connect(str(path))
        except (ConnectionRefusedError, FileNotFoundError):
            return True
        except OSError:
            return False
    return False
