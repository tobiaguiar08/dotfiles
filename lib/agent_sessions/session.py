"""What every coding agent has in common, and the contract that an adapter meets."""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol


class AgentError(Exception):
    """An agent did not answer as expected."""


@dataclass(frozen=True, slots=True)
class Session:
    agent: str
    id: str
    title: str  # empty if the agent has none
    cwd: str  # the folder in which the agent finds it again
    updated: datetime  # with a time zone
    transcript: str  # where the text is; only the adapter knows what it means


@dataclass(frozen=True, slots=True)
class Turn:
    role: Literal["user", "assistant"]
    text: str


class Adapter(Protocol):
    """One coding agent. A method that reads can raise AgentError."""

    @property
    def name(self) -> str:
        """The name that the user sees and types."""
        ...

    @property
    def variables(self) -> tuple[str, ...]:
        """Environment variables that say where the agent keeps its sessions."""
        ...

    def installed(self) -> bool: ...

    def sessions(self) -> list[Session]:
        """The ones that a person can continue, in any order."""
        ...

    def running(self) -> frozenset[str]:
        """Ids of sessions that must not be opened a second time."""
        ...

    def turns(self, transcript: str) -> Iterator[Turn]:
        """The conversation without tool traffic, oldest first."""
        ...

    def new(self) -> list[str]:
        """The command that starts a session."""
        ...

    def resume(self, session_id: str) -> list[str]: ...
