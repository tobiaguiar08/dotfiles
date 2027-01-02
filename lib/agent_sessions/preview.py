"""The end of a conversation, as text."""

from collections import deque
from collections.abc import Iterable, Iterator

from agent_sessions import text
from agent_sessions.session import Turn

TURNS = 40


def render(turns: Iterable[Turn]) -> Iterator[str]:
    last: deque[Turn] = deque(maxlen=TURNS)
    count = 0
    for turn in turns:
        last.append(turn)
        count += 1
    if not count:
        yield "(no messages)"
    elif count > TURNS:
        yield f"({count - TURNS} earlier messages not shown)\n"
    for turn in last:
        yield f"── {turn.role} ──\n{text.block(turn.text)}\n"
