"""Let one nvim read changed files again, and wait for results about that text."""

import json
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from axi.command import CommandError
from nvim_axi.server import QUERY, NoAnswer, Server, State, evaluate, parse_state

_POLL_INTERVAL = 0.1
# nvim ends the run at the timeout. This is the extra time to hear about it.
_GRACE = 2.0
_CHECK = Path(__file__).with_name("check.lua").read_text(encoding="utf-8")
_SOURCE = f"local function read_state()\n{QUERY}\nend\n{_CHECK}"


@dataclass(frozen=True, slots=True)
class Unconfirmed:
    path: str
    client: str
    reason: str


@dataclass(frozen=True, slots=True)
class Checked:
    """`confirmed` counts pairs of a file and a language server."""

    state: State
    confirmed: int
    unconfirmed: Sequence[Unconfirmed]


def check(server: Server, state: State, buffers: Sequence[int], timeout: int) -> Checked:
    """Numbers are the only input that reaches the Lua code."""
    deadline = time.monotonic() + timeout
    run = _start(server, buffers, deadline)
    while True:
        try:
            reply = evaluate(server, _SOURCE, f"{{'run': {run}}}")
        except NoAnswer:
            reply = {"done": False}
        if reply.get("lost"):
            raise CommandError("the result was not kept", ["Run the same command again"])
        if reply["done"]:
            return _checked(reply, state)
        if time.monotonic() > deadline + _GRACE:
            raise CommandError("nvim stopped answering during the check")
        time.sleep(_POLL_INTERVAL)


def _start(server: Server, buffers: Sequence[int], deadline: float) -> int:
    while True:
        left = max(int((deadline - time.monotonic()) * 1000), 1)
        numbers = ", ".join(map(str, buffers))
        try:
            reply = evaluate(server, _SOURCE, f"{{'buffers': [{numbers}], 'timeout': {left}}}")
        except NoAnswer as err:
            raise CommandError(f"the check did not start: {err}") from err
        if "run" in reply:
            return int(reply["run"])
        if time.monotonic() > deadline:
            raise CommandError("another check is still running", ["Run the same command again"])
        time.sleep(_POLL_INTERVAL)


def _checked(reply: dict[str, Any], before: State) -> Checked:
    if not reply["state"]:
        raise CommandError("nvim could not read the results of the check")
    state = parse_state(json.loads(reply["state"]))
    paths = {buffer.number: buffer.path for buffer in before.buffers}
    unconfirmed = [
        Unconfirmed(paths[item["buffer"]], item["client"] or "none", item["reason"])
        for item in reply["results"]
        if item["reason"]
    ]
    asked = {item["buffer"] for item in reply["results"] if not item["reason"]}
    for buffer in state.buffers:
        if buffer.number in asked and buffer.differs_from_disk():
            unconfirmed.append(Unconfirmed(buffer.path, "none", "nvim has not read it again"))
    confirmed = sum(not item["reason"] for item in reply["results"])
    return Checked(state, confirmed, unconfirmed)
