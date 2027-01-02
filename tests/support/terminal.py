"""A terminal that a test types into: a private tmux."""

import re
import shlex
import subprocess
import time
from collections.abc import Callable, Mapping
from pathlib import Path

_DEADLINE = 10.0


class Terminal:
    def __init__(self, directory: Path, folder: Path, env: Mapping[str, str]) -> None:
        self._tmux = ["tmux", "-S", str(directory / "tmux"), "-f", "/dev/null"]
        # The server gets a PATH without the programs of the test.
        server = {"HOME": env["HOME"], "PATH": "/usr/local/bin:/usr/bin:/bin", "LC_ALL": "C.UTF-8"}
        size = ("-x", "150", "-y", "50")
        self.run("new-session", "-d", *size, "-c", str(folder), "env", "PS1=$ ", "sh", env=server)
        for name, value in env.items():
            self.type(f"export {name}={shlex.quote(value)}")
        self.type("clear")

    def run(self, *command: str, env: Mapping[str, str] | None = None) -> str:
        return subprocess.run(
            [*self._tmux, *command], env=env, check=True, capture_output=True, text=True
        ).stdout

    def type(self, text: str, *keys: str) -> None:
        self.run("send-keys", "-t", ":0.0", "-l", text)
        self.press(*keys or ("Enter",))

    def press(self, *keys: str) -> None:
        self.run("send-keys", "-t", ":0.0", *keys)

    def shows(self, text: str) -> str:
        """Wait for the text, and return the screen."""
        return self.wait(lambda: self.screen() if text in self.screen() else "", f"no {text!r}")

    def matches(self, pattern: str) -> str:
        """Wait for the pattern, and return the text that matches."""

        def found() -> str:
            match = re.search(pattern, self.screen(), re.MULTILINE)
            return match[0] if match else ""

        return self.wait(found, f"no {pattern!r}")

    def screen(self) -> str:
        return self.run("capture-pane", "-p", "-t", ":0.0")

    def wait(self, ready: Callable[[], str], problem: str) -> str:
        end = time.monotonic() + _DEADLINE
        while time.monotonic() < end:
            if answer := ready():
                return answer
            time.sleep(0.05)
        raise AssertionError(f"{problem} in:\n{self.screen()}")

    def close(self) -> None:
        subprocess.run([*self._tmux, "kill-server"], check=False, capture_output=True)
