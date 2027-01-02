"""A private nvim and tmux for a test, away from the ones in use."""

import os
import re
import signal
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

COMMAND = Path(__file__).parents[2] / "tools/nvim/nvim-axi"
_DEADLINE = 10.0

# A server inside nvim that accepts every request.
START_CLIENT = """
vim.lsp.start({ name = "fake", root_dir = "/work", cmd = function()
  return {
    request = function(method, _, reply)
      if method == "initialize" then reply(nil, { capabilities = {} }) end
      return true, 1
    end,
    notify = function() return true end,
    is_closing = function() return false end,
    terminate = function() end,
  }
end })
"""


@dataclass(frozen=True)
class Result:
    status: int
    output: str


class Desktop:
    def __init__(self, directory: Path) -> None:
        self.files = directory / "files"
        self.files.mkdir()
        runtime = directory / "run"
        runtime.mkdir(mode=0o700)
        self.runtime = runtime
        private = {k: v for k, v in os.environ.items() if not k.startswith(("TMUX", "NVIM"))}
        self.env = {
            **private,
            "XDG_RUNTIME_DIR": str(runtime),
            "TMUX_TMPDIR": str(runtime),
        }
        self._processes: list[subprocess.Popen[bytes]] = []
        self._frozen: list[int] = []

    def axi(self, *arguments: str, **variables: str) -> Result:
        result = subprocess.run(
            [COMMAND, *arguments],
            cwd=self.files,
            env={**self.env, **variables},
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.stderr == ""
        return Result(result.returncode, result.stdout)

    def nvim(self, *names: str) -> int:
        process = subprocess.Popen(
            ["nvim", "--clean", "--headless", *names],
            cwd=self.files,
            env=self.env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        self._processes.append(process)
        return self._ready(lambda: [pid for pid in self._pids() if pid == process.pid])

    def nvim_in_tmux(self, session: str, *server: str) -> int:
        before = self._pids()
        self.tmux(
            *server, "new-session", "-d", "-s", session, "-c", str(self.files), "nvim --clean"
        )
        return self._ready(lambda: [pid for pid in self._pids() if pid not in before])

    def tmux(self, *arguments: str) -> str:
        command = ["tmux", "-f", "/dev/null", *arguments]
        return subprocess.run(
            command, env=self.env, check=True, capture_output=True, text=True
        ).stdout.strip()

    def lua(self, pid: int, source: str) -> str:
        quoted = source.replace("'", "''")
        expression = f"luaeval('(function() {quoted} end)()')"
        command = ["nvim", "--server", str(self._socket(pid)), "--remote-expr", expression]
        result = subprocess.run(command, env=self.env, check=True, capture_output=True, text=True)
        return result.stdout

    def wait_for_instances(self, count: int) -> None:
        self._ready(lambda: self._pids() if len(self._pids()) == count else [])

    def wait_until(self, holds: Callable[[], bool]) -> None:
        end = time.monotonic() + _DEADLINE
        while not holds():
            if time.monotonic() > end:
                raise TimeoutError("the awaited state did not come")
            time.sleep(0.02)

    def freeze(self, pid: int) -> None:
        os.kill(pid, signal.SIGSTOP)
        self._frozen.append(pid)

    def kill(self, pid: int) -> None:
        os.kill(pid, signal.SIGKILL)

    def close(self) -> None:
        # A frozen instance does not end with its terminal.
        for pid in self._frozen:
            self.kill(pid)
        for process in self._processes:
            process.kill()
            process.wait()
        for server in ("default", "other"):
            command = ["tmux", "-L", server, "kill-server"]
            subprocess.run(command, env=self.env, capture_output=True, check=False)

    def _socket(self, pid: int) -> Path:
        return self.runtime / f"nvim.{pid}.0"

    def _pids(self) -> list[int]:
        names = (re.fullmatch(r"nvim\.(\d+)\.0", path.name) for path in self.runtime.iterdir())
        return [int(name[1]) for name in names if name]

    def _ready(self, started: Callable[[], list[int]]) -> int:
        end = time.monotonic() + _DEADLINE
        while time.monotonic() < end:
            for pid in started():
                # Answers only after the files of the command line are open.
                if self.lua(pid, "return vim.v.vim_did_enter") == "1":
                    return pid
            time.sleep(0.02)
        raise TimeoutError("nvim did not start")
