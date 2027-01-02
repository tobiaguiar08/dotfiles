from datetime import UTC, datetime

import pytest

from agent_sessions.adapters.cline import Cline
from agent_sessions.session import AgentError, Session, Turn
from support.agents import Agents


def text(content: str) -> list[dict[str, str]]:
    return [{"type": "text", "text": content}]


def test_session_is_described(agents: Agents) -> None:
    path = agents.cline("s1")
    when = datetime(2026, 3, 3, 10, tzinfo=UTC)
    expected = Session("cline", "s1", "title of s1", str(agents.work), when, str(path))
    assert Cline().sessions() == [expected]


@pytest.mark.parametrize("metadata", [None, {}, {"title": ""}])
def test_title_is_the_prompt_otherwise(agents: Agents, metadata: object) -> None:
    agents.cline("s1", metadata=metadata)
    assert [session.title for session in Cline().sessions()] == ["the prompt"]


@pytest.mark.parametrize("kind", [{"interactive": False}, {"isSubagent": True}])
def test_session_that_nobody_can_continue_is_left_out(
    agents: Agents, kind: dict[str, bool]
) -> None:
    agents.cline("s1", **kind)
    assert Cline().sessions() == []


def test_no_sessions(agents: Agents) -> None:
    assert Cline().sessions() == []


@pytest.mark.parametrize(
    ("script", "message"),
    [
        ("exit 4", "`cline history` failed with exit status 4"),
        ("echo no json", "did not print JSON"),
        ("echo '{}'", "did not print a list"),
        ("echo '[3]'", "did not print a list"),
        ("echo '[{}]'", "unknown form"),
        ('echo "[{\\"interactive\\": true, \\"isSubagent\\": false}]"', "unknown form"),
    ],
)
def test_wrong_answer(agents: Agents, script: str, message: str) -> None:
    agents.program("cline", script)
    with pytest.raises(AgentError, match=message):
        Cline().sessions()


@pytest.mark.parametrize(
    "changed",
    [
        {"metadata": "x"},
        {"metadata": {"title": 5}},
        {"cwd": None},
        {"sessionId": 5},
        {"messagesPath": 5},
        {"updatedAt": "soon"},
    ],
)
def test_session_in_an_unknown_form(agents: Agents, changed: dict[str, object]) -> None:
    agents.cline("s1", **changed)
    with pytest.raises(AgentError, match="unknown form"):
        Cline().sessions()


def test_every_session_is_asked_for(agents: Agents) -> None:
    agents.program("cline", 'echo "$@" >"$HOME/asked"; echo "[]"')
    Cline().sessions()
    assert (agents.home / "asked").read_text() == "history --json --limit 10000\n"


@pytest.mark.parametrize(
    ("role", "content", "expected"),
    [
        ("user", text('<user_input mode="act">typed</user_input>'), [Turn("user", "typed")]),
        ("user", "typed", [Turn("user", "typed")]),
        ("assistant", text("answer"), [Turn("assistant", "answer")]),
        ("user", text("<hook_context source='x'>added</hook_context>"), []),
        ("user", [{"type": "tool_result", "content": "x"}], []),
        ("assistant", [{"type": "thinking", "thinking": "x"}], []),
        ("system", "x", []),
    ],
)
def test_turns(agents: Agents, role: str, content: object, expected: list[Turn]) -> None:
    path = agents.cline("s1", (role, content))
    assert list(Cline().turns(str(path))) == expected


def test_session_without_messages(agents: Agents) -> None:
    assert list(Cline().turns("")) == []


@pytest.mark.parametrize("stored", ["{", "[]", "{}", '{"messages": [3]}'])
def test_unknown_messages(agents: Agents, stored: str) -> None:
    path = agents.home / "x.json"
    path.write_text(stored)
    with pytest.raises(AgentError, match="unknown form"):
        list(Cline().turns(str(path)))
