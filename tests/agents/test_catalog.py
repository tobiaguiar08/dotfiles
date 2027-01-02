from agent_sessions import catalog
from agent_sessions.adapters import ADAPTERS
from support.agents import Agents, said


def test_last_used_first_across_agents(agents: Agents) -> None:
    agents.claude("old", said("a", at="2026-03-01T10:00:00Z"))
    agents.cline("middle", updatedAt="2026-03-02T10:00:00Z")
    agents.claude("new", said("a", at="2026-03-03T10:00:00Z"))
    found = catalog.read(ADAPTERS)
    assert ([s.id for s in found.sessions], found.problems) == (["new", "middle", "old"], [])


def test_agent_that_fails_does_not_hide_the_other(agents: Agents) -> None:
    agents.claude("s1", said("a"))
    agents.program("cline", "exit 1")
    found = catalog.read(ADAPTERS)
    assert [s.id for s in found.sessions] == ["s1"]
    assert found.problems == ["cline: sessions missing, `cline history` failed with exit status 1"]


def test_sessions_are_shown_when_the_open_ones_are_unknown(agents: Agents) -> None:
    agents.claude("s1", said("a"))
    agents.program("claude", "exit 1")
    found = catalog.read(ADAPTERS)
    assert ([s.id for s in found.sessions], len(found.problems)) == (["s1"], 1)
