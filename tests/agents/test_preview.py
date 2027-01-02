import pytest

from agent_sessions.preview import TURNS, render
from agent_sessions.session import Turn


def test_turns_in_order() -> None:
    shown = list(render([Turn("user", "a"), Turn("assistant", "b")]))
    assert shown == ["── user ──\na\n", "── assistant ──\nb\n"]


def test_only_the_end_of_a_long_session() -> None:
    first, *rest = render(Turn("user", str(number)) for number in range(TURNS + 3))
    assert first == "(3 earlier messages not shown)\n"
    assert [rest[0], len(rest)] == ["── user ──\n3\n", TURNS]


def test_empty_session() -> None:
    assert list(render([])) == ["(no messages)"]


@pytest.mark.parametrize("unsafe", ["\x1b", "\x07", "\x9b", "\u202e"])
def test_text_cannot_control_the_terminal(unsafe: str) -> None:
    assert list(render([Turn("user", f"a{unsafe}\n\tb")])) == ["── user ──\na\ufffd\n\tb\n"]
