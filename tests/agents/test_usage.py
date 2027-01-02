import subprocess

from support.agents import Agents
from support.command import TOOLS

COMMAND = TOOLS / "agents/agent-sessions"


def run(agents: Agents, *arguments: str, path: str) -> tuple[int, str]:
    result = subprocess.run(
        ["/usr/bin/env", "python3", COMMAND, *arguments],
        env={**agents.env, "PATH": path},
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode, result.stdout + result.stderr


def test_help_needs_no_agent(agents: Agents) -> None:
    status, output = run(agents, "--help", path="/usr/bin:/bin")
    assert (status, "Agents: claude, cline" in output) == (0, True)


def test_no_agent_installed(agents: Agents) -> None:
    status, output = run(agents, path="/usr/bin:/bin")
    assert (status, output) == (1, "agent-sessions: none of these is installed: claude, cline\n")


def test_preview_of_an_unknown_agent(agents: Agents) -> None:
    status, output = run(agents, "--preview", "x", "y", path="/usr/bin:/bin")
    assert (status, output) == (1, "agent-sessions: unknown agent x, known: claude, cline\n")
