import os
from pathlib import Path

import pytest

from support.agents import Agents


@pytest.fixture
def agents(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Agents:
    """A home with its own `claude` and `cline`, which this process uses too."""
    agents = Agents(tmp_path)
    for name in list(os.environ):
        if name.startswith(("CLAUDE", "CLINE", "TMUX", "FZF")):
            monkeypatch.delenv(name)
    for name, value in agents.env.items():
        monkeypatch.setenv(name, value)
    return agents
