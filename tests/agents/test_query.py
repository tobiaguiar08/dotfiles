import time

import pytest

from agent_sessions.adapters import query
from agent_sessions.session import AgentError
from support.agents import Agents


def test_agent_that_hangs(agents: Agents) -> None:
    agents.program("slow", "exec sleep 30")
    start = time.monotonic()
    with pytest.raises(AgentError, match=r"`slow list` did not answer within 0\.2 s"):
        query.records(["slow", "list"], timeout=0.2)
    assert time.monotonic() - start < 5


def test_agent_that_is_gone(agents: Agents) -> None:
    with pytest.raises(AgentError, match="`nowhere` does not start"):
        query.records(["nowhere"], timeout=1)
