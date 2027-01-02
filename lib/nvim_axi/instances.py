"""Join what nvim and tmux know, and pick the instances a caller names."""

import re
from collections.abc import Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path

from axi.command import CommandError, UsageError
from nvim_axi import tmux
from nvim_axi.server import NoAnswer, Server, State, find_servers, read_state
from nvim_axi.tmux import Pane

_TARGET = re.compile(r"%[0-9]+|[0-9]+|[^:]+:[0-9]+(\.[0-9]+)?")


@dataclass(frozen=True, slots=True)
class Place:
    """Where an instance runs. Without a pane, only the pid names it."""

    pid: int
    panes: Sequence[Pane]
    nested: bool = False

    @property
    def target(self) -> str:
        return self.panes[0].target if self.panes else str(self.pid)

    def matches(self, target: str) -> bool:
        return target == str(self.pid) or any(
            target in (pane.id, pane.target, f"{pane.session}:{pane.window}") for pane in self.panes
        )


@dataclass(frozen=True, slots=True)
class Instance:
    server: Server
    place: Place
    state: State


@dataclass(frozen=True, slots=True)
class Unreadable:
    place: Place
    reason: str


@dataclass(frozen=True, slots=True)
class Found:
    instances: Sequence[Instance]
    unreadable: Sequence[Unreadable]
    stale_sockets: int
    lookup_problem: str | None = None

    @property
    def doubts(self) -> list[str]:
        """Why something that was not found may exist all the same."""
        silent = ", ".join(item.place.target for item in self.unreadable)
        return [
            *([f"Not certain, these instances did not answer: {silent}"] if silent else []),
            *([f"Not certain, {self.lookup_problem}"] if self.lookup_problem else []),
        ]

    def narrow(self, target: str | None) -> "Found":
        if target is None:
            return self
        if not _TARGET.fullmatch(target):
            raise UsageError(
                f"{target!r} is not a target",
                ["Use session:window, session:window.pane, a pane id such as %7, or a pid"],
            )
        instances = [item for item in self.instances if item.place.matches(target)]
        unreadable = [item for item in self.unreadable if item.place.matches(target)]
        if instances:
            return replace(self, instances=instances, unreadable=unreadable)
        if unreadable:
            raise CommandError(f"nvim in {target} cannot be read: {unreadable[0].reason}")
        places = [item.place for item in self.instances]
        places += [item.place for item in self.unreadable]
        known = ", ".join(place.target for place in places)
        raise CommandError(
            f"no nvim runs in {target}",
            [f"nvim runs in: {known or 'no place'}", *self.doubts],
        )


def only_one(found: Found, target: str) -> Instance:
    if len(found.instances) > 1:
        names = ", ".join(item.place.target for item in found.instances)
        raise UsageError(f"{target} holds several nvim instances", [f"Choose one of: {names}"])
    return found.instances[0]


def discover() -> Found:
    servers, stale = find_servers()
    with ThreadPoolExecutor(max_workers=max(len(servers), 1)) as pool:
        replies = list(pool.map(_try_read, servers))
    # The server process has no terminal. Its parent is the nvim that drew the
    # screen first, which is the best guess when it does not answer.
    ui_pids = {
        server.pid: reply.ui_pids if isinstance(reply, State) else _parent_nvim(server.pid)
        for server, reply in zip(servers, replies, strict=True)
    }
    problem = None
    panes: Mapping[str, list[Pane]] = {}
    ttys: Mapping[int, str] = {}
    try:
        panes = tmux.panes_by_tty()
        ttys = tmux.ttys(pid for pids in ui_pids.values() for pid in pids)
    except tmux.LookupFailed as err:
        problem = f"{err}, so targets are pids"

    instances: list[Instance] = []
    unreadable: list[Unreadable] = []
    for server, reply in zip(servers, replies, strict=True):
        shown_in = [
            pane for pid in ui_pids[server.pid] for pane in panes.get(ttys.get(pid, ""), [])
        ]
        if isinstance(reply, State):
            instances.append(Instance(server, _place(server.pid, shown_in, reply, panes), reply))
        else:
            unreadable.append(Unreadable(Place(server.pid, shown_in), str(reply)))
    return Found(instances, unreadable, stale, problem)


def _try_read(server: Server) -> State | NoAnswer:
    try:
        return read_state(server)
    except NoAnswer as err:
        return err


def _place(pid: int, shown_in: list[Pane], state: State, panes: Mapping[str, list[Pane]]) -> Place:
    if shown_in or not state.ui_pids:
        return Place(pid, shown_in)
    # A terminal that is not a pane, but inside one: nvim in the terminal of
    # another nvim. Pane ids repeat between tmux servers, so compare both.
    server = state.tmux.split(",")[1:2]
    outer = [
        pane
        for group in panes.values()
        for pane in group
        if [pane.server_pid] == server and pane.id == state.tmux_pane
    ]
    return Place(pid, outer, nested=bool(outer))


def _parent_nvim(pid: int) -> list[int]:
    try:
        # The name in the second field can hold spaces and brackets.
        parent = int(Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[1])
        name = Path(f"/proc/{parent}/comm").read_text().strip()
    except OSError:
        return []
    return [parent] if name == "nvim" else []
