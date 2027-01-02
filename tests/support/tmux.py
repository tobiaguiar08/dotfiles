"""Private tmux servers, and terminals that are attached to them."""

import os
import re
import shlex
import shutil
import signal
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from support.command import TOOLS
from support.terminal import Terminal

COMMAND = TOOLS / "tmux/tmux-windows"
_DEADLINE = 10.0

# Chooses the first row that has the text of the file `choice`.
_FZF = """\
printf '%s\\n' "$@" > "$HOME/arguments"
cat > "$HOME/rows.part"
mv "$HOME/rows.part" "$HOME/rows"
[ ! -x "$HOME/meanwhile" ] || "$HOME/meanwhile"
grep -m 1 -F -- "$(cat "$HOME/choice")" "$HOME/rows"
"""


@dataclass(frozen=True)
class Result:
    status: int
    errors: str


class Tmux:
    """The servers of one user. `directory` is short, as the path of a socket must be."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory
        self.home = directory / "home"
        self._programs = directory / "bin"
        self.sockets = directory / f"tmux-{os.getuid()}"
        for path in (self.home, self._programs):
            path.mkdir()
        self.env = {
            "HOME": str(self.home),
            "LC_ALL": "C.UTF-8",
            "PATH": f"{self._programs}:{os.environ['PATH']}",
            "SHELL": "/bin/sh",
            "TERM": "xterm-256color",
            "TMUX_TMPDIR": str(directory),
        }
        self._frozen: list[int] = []
        self._terminals: list[Terminal] = []
        self.program("fzf", _FZF)
        self.choose("no row has this")

    def program(self, name: str, script: str) -> None:
        """Put a shell script in front of the real program."""
        _script(self._programs / name, script)

    def home_program(self, name: str, script: str) -> None:
        path = self.home / name
        path.parent.mkdir(parents=True)
        _script(path, script)

    def real_fzf(self) -> None:
        (self._programs / "fzf").unlink()

    def no_fzf(self) -> None:
        self.real_fzf()
        for name in ("python3", "sh", "tmux"):
            (self._programs / name).symlink_to(shutil.which(name) or "")
        self.env["PATH"] = str(self._programs)

    def choose(self, text: str) -> None:
        (self.home / "choice").write_text(text)

    def meanwhile(self, script: str) -> None:
        """Run this while the list is open."""
        _script(self.home / "meanwhile", script)

    def start(
        self,
        server: str,
        session: str,
        *options: str,
        name: str = "main",
        config: str = "/dev/null",
    ) -> None:
        """One window with a shell."""
        new = ("new-session", "-d", "-x", "150", "-y", "50", "-s", session, "-n", name)
        self.run(server, "-f", config, *new, *options, "sh")
        self.wait_for_shell(server, session)

    def wait_for_shell(self, server: str, target: str) -> None:
        program = "#{pane_current_command}"
        self.wait(lambda: self.show(server, target, program) == "sh", "the shell did not start")

    def run(self, server: str, *arguments: str) -> str:
        return subprocess.run(
            ["tmux", "-L", server, *arguments],
            env=self.env,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.removesuffix("\n")

    def show(self, server: str, target: str, layout: str) -> str:
        return self.run(server, "display-message", "-p", "-t", target, layout)

    def sessions(self, server: str) -> list[str]:
        return self.run(server, "list-sessions", "-F", "#{session_name}").splitlines()

    def places(self, server: str) -> dict[str, str]:
        """Session and window of every terminal of the server."""
        layout = "#{client_name} #{session_name}:#{window_index}"
        lines = self.run(server, "list-clients", "-F", layout).splitlines()
        return dict(line.split(" ", 1) for line in lines)

    def wait(self, ready: Callable[[], bool], problem: str) -> None:
        end = time.monotonic() + _DEADLINE
        while not ready():
            if time.monotonic() > end:
                raise AssertionError(problem)
            time.sleep(0.02)

    def freeze(self, server: str) -> None:
        pid = int(self.show(server, "", "#{pid}"))
        os.kill(pid, signal.SIGSTOP)
        self._frozen.append(pid)

    def ends_first(self, server: str) -> Path:
        """A directory with a `tmux` that ends this server before the tool goes there."""
        directory = self._directory / "late"
        directory.mkdir()
        real = shutil.which("tmux")
        script = f"""\
case "$*" in *attach-session*)
    while {real} -N -L {shlex.quote(server)} kill-server 2>/dev/null; do :; done
esac
exec {real} "$@\""""
        _script(directory / "tmux", script)
        return directory

    def crash(self, server: str) -> None:
        """Leaves the socket behind."""
        os.kill(int(self.show(server, "", "#{pid}")), signal.SIGKILL)
        self.wait(lambda: not self._answers(server), f"{server} still runs")

    def terminal(self) -> Terminal:
        """Outside of every server in `sockets`."""
        directory = self._directory / f"terminal{len(self._terminals)}"
        directory.mkdir()
        terminal = Terminal(directory, self.home, self.env)
        self._terminals.append(terminal)
        terminal.type("unset TMUX TMUX_PANE; clear")
        return terminal

    def attached(self, server: str, session: str) -> Terminal:
        terminal = self.terminal()
        terminal.type(f"tmux -L {server} attach -t {session}")
        self.arrives(terminal, server)
        return terminal

    def arrives(self, terminal: Terminal, server: str) -> str:
        """Wait for the terminal on this server, and return its session and window."""
        name = tty(terminal)
        self.wait(lambda: name in self.places(server), f"{name} is not on {server}")
        return self.places(server)[name]

    def find(self, client: str | None = None, server: str = "here") -> Result:
        """Run the tool for a terminal of a server, or outside of tmux."""
        inside = {"TMUX": f"{self.sockets / server},1,0"} if client else {}
        result = subprocess.run(
            [COMMAND, *(["--client", client] if client else [])],
            env={**self.env, **inside},
            capture_output=True,
            text=True,
            check=False,
            timeout=_DEADLINE,
        )
        return Result(result.returncode, result.stdout + result.stderr)

    def popup(self, terminal: Terminal) -> None:
        name = tty(terminal)
        popup = f"display-popup -c {name} -w 90% -h 90% -EE '{COMMAND} --client {name}'"
        self.run("here", "run-shell", "-b", "-C", popup)

    def type(self, server: str, target: str, command: str) -> None:
        """Into the shell of a window, with or without a terminal that shows it."""
        self.run(server, "send-keys", "-t", target, "-l", command)
        self.run(server, "send-keys", "-t", target, "Enter")

    def wait_for_rows(self) -> list[str]:
        self.wait((self.home / "rows").exists, "no list")
        return self.rows

    @property
    def rows(self) -> list[str]:
        """What the list showed."""
        text = (self.home / "rows").read_text()
        return [row.split("\t", 3)[3] for row in text.split("\n")]

    @property
    def columns(self) -> list[list[str]]:
        return [re.split(" {2,}", row.strip()) for row in self.rows]

    @property
    def arguments(self) -> str:
        return (self.home / "arguments").read_text()

    def close(self) -> None:
        for terminal in self._terminals:
            terminal.close()
        for pid in self._frozen:
            os.kill(pid, signal.SIGCONT)
        # Also a server that no test asked for.
        for socket in (*self.sockets.glob("*"), *self._directory.glob("outside*")):
            subprocess.run(
                ["tmux", "-N", "-S", socket, "kill-server"],
                env=self.env,
                check=False,
                capture_output=True,
            )

    def _answers(self, server: str) -> bool:
        command = ["tmux", "-N", "-L", server, "list-sessions"]
        return not subprocess.run(
            command, env=self.env, check=False, capture_output=True
        ).returncode


def tty(terminal: Terminal) -> str:
    """Also the name of the terminal in tmux."""
    return terminal.run("display-message", "-p", "-t", ":0.0", "#{pane_tty}").strip()


def _script(path: Path, script: str) -> None:
    path.write_text(f"#!/bin/sh\n{script}\n")
    path.chmod(0o755)
