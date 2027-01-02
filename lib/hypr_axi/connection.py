"""Find the running Hyprland and ask it questions through its socket.

The socket answers as hyprctl does, which exits 0 for a request that failed.
"""

import json
import os
import socket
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

    def flag(self, name: str) -> bool:
        value = self._values.get(name)
        if not isinstance(value, bool):
            raise self._unknown(f"no true or false in {name!r}")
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
    path: Path

    def objects(self, request: str) -> list[Fields]:
        return [Fields(request, item) for item in self._list(request)]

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
            with socket.socket(socket.AF_UNIX) as connection:
                connection.settimeout(_TIMEOUT)
                connection.connect(str(self.path))
                connection.sendall(request.encode())
                while part := connection.recv(65536):
                    answer += part
        # A full queue of connections, from a Hyprland that hangs for longer.
        except (TimeoutError, BlockingIOError) as err:
            raise CommandError(f"Hyprland did not answer within {_TIMEOUT:.0f} s") from err
        except OSError as err:
            raise CommandError(f"the connection to Hyprland failed: {err.strerror}") from err
        return answer.decode(errors="replace")


def connect() -> Hyprland:
    """The session of the caller, or else the only one that runs.

    A tmux server keeps the variable of the session it was started in, which
    may have ended.
    """
    runtime = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")
    paths = sorted(runtime.glob("hypr/*/.socket.sock"))
    running = {path.parent.name: path for path in paths if not _ended(path)}
    own = running.get(os.environ.get(_SESSION, ""))
    if own:
        return Hyprland(own)
    if not running:
        raise CommandError(f"Hyprland is not running: nothing listens in {runtime}/hypr")
    if len(running) > 1:
        raise CommandError(
            f"{len(running)} Hyprland sessions are running, and {_SESSION} names none of them",
            [f"Run `{_SESSION}={name} hypr-axi`" for name in running],
        )
    return Hyprland(*running.values())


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
