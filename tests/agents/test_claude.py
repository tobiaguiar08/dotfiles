import os
from datetime import UTC, datetime
from pathlib import Path

import pytest

from agent_sessions.adapters.claude import Claude
from agent_sessions.session import AgentError, Session, Turn
from support.agents import Agents, said


def only() -> Session:
    [session] = Claude().sessions()
    return session


def title(name: str, text: str) -> dict[str, str]:
    key = {"custom-title": "customTitle", "ai-title": "aiTitle"}[name]
    return {"type": name, key: text}


def test_session_is_described(agents: Agents) -> None:
    path = agents.claude("s1", said("hello"), title("ai-title", "Greeting"))
    when = datetime(2026, 3, 2, 10, tzinfo=UTC)
    assert only() == Session("claude", "s1", "Greeting", "/work", when, str(path))


def test_time_is_the_last_message_not_the_file(agents: Agents) -> None:
    last = said("b", role="assistant", at="2026-03-04T10:00:00Z")
    path = agents.claude("s1", said("a"), last, {"type": "mode", "timestamp": "2026-05-01T00:00Z"})
    os.utime(path, (2e9, 2e9))
    assert only().updated == datetime(2026, 3, 4, 10, tzinfo=UTC)


def test_folder_is_the_first_one(agents: Agents) -> None:
    agents.claude("s1", said("a", cwd="/first"), said("b", cwd="/later"))
    assert only().cwd == "/first"


@pytest.mark.parametrize(
    ("records", "expected"),
    [
        ([said("prompt")], "prompt"),
        ([said("prompt"), title("ai-title", "one"), title("ai-title", "two")], "two"),
        ([title("custom-title", "mine"), said("prompt"), title("ai-title", "its")], "mine"),
        ([title("custom-title", "one"), title("custom-title", "two"), said("prompt")], "two"),
        ([said("added", isMeta=True), said("prompt")], "prompt"),
        ([said("<local-command-caveat>x</local-command-caveat>"), said("prompt")], "prompt"),
        ([said("added", isMeta=True)], ""),
    ],
    ids=["prompt", "last", "custom-wins", "last-custom", "meta", "tags", "none"],
)
def test_title(agents: Agents, records: list[dict[str, str]], expected: str) -> None:
    agents.claude("s1", *records)
    assert only().title == expected


@pytest.mark.parametrize(
    "damaged", [b"\0\0\0", b"\xff\xfe{", b'{"type": "user"', b"[]", b'{"type":"user","message":3}']
)
def test_damaged_line_is_skipped(agents: Agents, damaged: bytes) -> None:
    agents.claude("s1", damaged, said("hello"), damaged)
    assert only().title == "hello"


@pytest.mark.parametrize(
    "records", [[], [title("ai-title", "x")], [said("x", entrypoint="sdk-cli")]]
)
def test_session_that_nobody_can_continue_is_left_out(
    agents: Agents, records: list[dict[str, str]]
) -> None:
    agents.claude("s1", *records)
    assert Claude().sessions() == []


def test_no_folder_means_no_sessions(agents: Agents) -> None:
    assert Claude().sessions() == []


def test_other_config_folder(
    agents: Agents, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    agents.claude("s1", said("hello"))
    (agents.home / ".claude").rename(tmp_path / "other")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "other"))
    assert only().id == "s1"


def test_running(agents: Agents) -> None:
    agents.claude_runs("a", "b")
    assert Claude().running() == {"a", "b"}


def test_running_is_unknown(agents: Agents) -> None:
    agents.program("claude", "exit 3")
    with pytest.raises(AgentError, match="`claude agents` failed with exit status 3"):
        Claude().running()


TEXT = {"type": "text", "text": "answer"}


@pytest.mark.parametrize(
    ("record", "expected"),
    [
        (said("typed"), [Turn("user", "typed")]),
        (said([TEXT, TEXT], role="assistant"), [Turn("assistant", "answer\nanswer")]),
        (said("a <system-reminder>b</system-reminder>"), [Turn("user", "a")]),
        (said('<pasted_content id="1">a</pasted_content>'), [Turn("user", "a")]),
        (
            said("<command-name>/go</command-name><command-args>far</command-args>"),
            [Turn("user", "/go far")],
        ),
        (said("<bash-input>ls</bash-input>"), [Turn("user", "! ls")]),
        (said("typed", origin={"kind": "human"}), [Turn("user", "typed")]),
        (said("x", origin={"kind": "task-notification"}), []),
        (said("x", isSidechain=True), []),
        (said("x", isCompactSummary=True), []),
        (said([{"type": "tool_result", "content": "x"}]), []),
        (said([{"type": "thinking", "thinking": "x"}], role="assistant"), []),
    ],
)
def test_turns(agents: Agents, record: dict[str, str], expected: list[Turn]) -> None:
    path = agents.claude("s1", record)
    assert list(Claude().turns(str(path))) == expected


def test_turns_of_a_deleted_session(agents: Agents) -> None:
    with pytest.raises(AgentError, match="cannot read /gone"):
        list(Claude().turns("/gone"))
