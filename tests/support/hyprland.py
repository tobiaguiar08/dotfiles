"""A Hyprland that is only a socket, with a desktop that the test invents."""

import json
import os
import socket
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from support.command import Result, run

_Object = dict[str, Any]


def _place(key: str, name: str | None = None) -> _Object:
    """A workspace, as the other answers refer to it. Only some have a number."""
    special = key.startswith("special:")
    place = {"address": key, "type": "special" if special else "normal", "name": name or key}
    return {**place, "id": int(key)} if key.isdecimal() else place


def workspace(key: str, monitor: str, name: str | None = None) -> _Object:
    return {"id": None, **_place(key, name), "monitor": monitor}


def monitor(
    name: str, x: int, workspace: str, workspace_name: str | None = None, **changes: object
) -> _Object:
    return {
        "name": name,
        "x": x,
        "y": 0,
        "width": 1920,
        "height": 1080,
        "transform": 0,
        "scale": 1,
        "activeWorkspace": _place(workspace, workspace_name),
        "specialWorkspace": {"name": ""},
        "focused": False,
        "dpmsStatus": True,
        "disabled": False,
        **changes,
    }


def window(
    address: str, place: int | str, order: int, name: str | None = None, **changes: object
) -> _Object:
    return {
        "address": address,
        "workspace": _place(str(place), name),
        "class": "editor",
        "title": "notes",
        "pid": 42,
        "floating": False,
        "fullscreen": 0,
        "visible": True,
        "at": [0, 0],
        "size": [100, 100],
        "grouped": [],
        "focusHistoryID": order,
        **changes,
    }


def bind(modmask: int, key: str, description: str = "", **changes: object) -> _Object:
    return {
        "modmask": modmask,
        "key": key,
        "keycode": 0,
        "catch_all": False,
        "description": description,
        "submap": "",
        "locked": False,
        "release": False,
        "longPress": False,
        "dispatcher": "HL.Dispatcher(exec_cmd)",
        **changes,
    }


class Session:
    """One running Hyprland. `answers` maps a request to what it returns."""

    def __init__(self, runtime: Path, name: str) -> None:
        directory = runtime / "hypr" / name
        directory.mkdir(parents=True)
        (directory / "hyprland.lock").write_text("1\nwayland-7\n")
        self.answers: dict[str, object] = {
            "j/monitors all": [monitor("left", 0, "1", focused=True)],
            "j/workspaces": [workspace("1", "left")],
            "j/clients": [],
            "j/activewindow": {},
            "j/binds": [],
            "j/configerrors": [""],
            "j/animations": [[], []],
            "j/locked": {"locked": False},
            "j/version": {"version": "0.57.2"},
            "reload": "ok",
        }
        self.requests: list[str] = []
        # What a request does before it is answered.
        self.effects: dict[str, Callable[[], None]] = {}
        self._listener = socket.socket(socket.AF_UNIX)
        self.path = directory / ".socket.sock"
        self._waiting: list[socket.socket] = []
        self._listener.bind(str(self.path))
        self._listener.listen()
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self) -> None:
        while True:
            try:
                connection, _ = self._listener.accept()
            except OSError:
                return
            with connection:
                request = connection.recv(4096).decode()
                if request:
                    self.requests.append(request)
                    self.effects.get(request, lambda: None)()
                    answer = self.answers.get(request, "unknown request")
                    text = answer if isinstance(answer, str) else json.dumps(answer)
                    connection.sendall(text.encode())

    def hang(self) -> None:
        """Run on without accepting, until the queue of connections is full."""
        self.stop()
        self.path.unlink()
        self._listener = socket.socket(socket.AF_UNIX)
        self._listener.bind(str(self.path))
        self._listener.listen(0)

    def fill_queue(self) -> None:
        connection = socket.socket(socket.AF_UNIX)
        connection.connect(str(self.path))
        self._waiting.append(connection)

    def stop(self) -> None:
        """End as after a crash: the socket stays, nobody listens."""
        for connection in self._waiting:
            connection.close()
        if not self._thread.is_alive():
            self._listener.close()
            return
        # close() alone does not wake accept().
        self._listener.shutdown(socket.SHUT_RDWR)
        self._listener.close()
        self._thread.join()


class Computer:
    def __init__(self, directory: Path) -> None:
        self.runtime = directory
        # Without hypridle, nobody knows whether the user types.
        self._programs = directory / "bin"
        self._programs.mkdir()
        self.program("pgrep", "exit 1")
        private = {k: v for k, v in os.environ.items() if not k.startswith("HYPRLAND")}
        self.env = {
            **private,
            "XDG_RUNTIME_DIR": str(directory),
            "HOME": str(directory),
            "PATH": f"{self._programs}:{os.environ['PATH']}",
        }
        self._sessions: list[Session] = []

    def program(self, name: str, script: str) -> None:
        """Put a shell script in front of the real program."""
        path = self._programs / name
        path.write_text(f"#!/bin/sh\n{script}\n")
        path.chmod(0o755)

    def start(self, name: str) -> Session:
        session = Session(self.runtime, name)
        self._sessions.append(session)
        return session

    def axi(self, *arguments: str, **variables: str) -> Result:
        return run("hypr/hypr-axi", arguments, self.runtime, {**self.env, **variables})

    def close(self) -> None:
        for session in self._sessions:
            session.stop()
