"""The sessions of all agents together."""

from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from agent_sessions.session import Adapter, AgentError, Session


@dataclass(slots=True)
class Catalog:
    sessions: list[Session] = field(default_factory=list)  # last used first
    running: set[tuple[str, str]] = field(default_factory=set)  # agent and id
    problems: list[str] = field(default_factory=list)


def read(adapters: Sequence[Adapter]) -> Catalog:
    """What one agent cannot tell does not hide the others."""
    catalog = Catalog()
    with ThreadPoolExecutor() as pool:
        asked = [(a, pool.submit(a.sessions), pool.submit(a.running)) for a in adapters]
        for adapter, sessions, running in asked:
            try:
                catalog.sessions += sessions.result()
            except AgentError as err:
                catalog.problems.append(f"{adapter.name}: sessions missing, {err}")
            try:
                catalog.running |= {(adapter.name, name) for name in running.result()}
            except AgentError as err:
                catalog.problems.append(f"{adapter.name}: open sessions not marked, {err}")
    catalog.sessions.sort(key=lambda session: session.updated, reverse=True)
    return catalog
