"""Map the terminals of processes to tmux panes."""

import subprocess
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Pane:
    server_pid: str
    id: str
    session: str
    window: int
    index: int

    @property
    def target(self) -> str:
        return f"{self.session}:{self.window}.{self.index}"


class LookupFailed(Exception):
    """The panes exist or not, but they cannot be listed."""


def panes_by_tty() -> Mapping[str, list[Pane]]:
    """Empty without tmux or its server. Sessions in a group share their panes."""
    layout = "#{pane_tty} #{pid} #{pane_id} #{window_index} #{pane_index} #{session_name}"
    try:
        # -u: names in UTF-8 in every locale.
        result = _run(["tmux", "-u", "list-panes", "-a", "-F", layout])
    except FileNotFoundError:
        return {}
    if result.returncode != 0:
        if result.stderr.startswith(("no server running", "error connecting")):
            return {}
        raise LookupFailed("tmux cannot list its panes")
    panes: defaultdict[str, list[Pane]] = defaultdict(list)
    for line in result.stdout.splitlines():
        tty, server, pane, window, index, session = line.split(" ", 5)
        panes[tty].append(Pane(server, pane, session, int(window), int(index)))
    return panes


def ttys(pids: Iterable[int]) -> Mapping[int, str]:
    """The terminal of each process that has one."""
    wanted = ",".join(map(str, pids))
    if not wanted:
        return {}
    try:
        # Exits 1 when the processes are gone, which is an answer.
        result = _run(["ps", "-o", "pid=,tty=", "-p", wanted])
    except FileNotFoundError as err:
        raise LookupFailed("ps is not in PATH") from err
    lines = (line.split() for line in result.stdout.splitlines())
    return {int(pid): f"/dev/{tty}" for pid, tty in lines if tty != "?"}


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            capture_output=True,
            timeout=3,
            check=False,
            encoding="utf-8",
            errors="replace",
        )
    except subprocess.TimeoutExpired as err:
        raise LookupFailed(f"{command[0]} does not answer") from err
