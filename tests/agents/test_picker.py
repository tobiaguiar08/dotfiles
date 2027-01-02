"""The whole command, with the real fzf and tmux."""

import shutil
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

from support.agents import Agents, said
from support.command import TOOLS
from support.terminal import Terminal

COMMAND = TOOLS / "agents/agent-sessions"

pytestmark = pytest.mark.skipif(not shutil.which("fzf"), reason="fzf is not installed")


@pytest.fixture
def terminal(agents: Agents) -> Iterator[Terminal]:
    # Not tmp_path: the path of a socket has at most 107 characters.
    with tempfile.TemporaryDirectory() as directory:
        terminal = Terminal(Path(directory), agents.home, agents.env)
        yield terminal
        terminal.close()


def choose(terminal: Terminal, query: str, *keys: str) -> None:
    terminal.type(f"{COMMAND}; echo status=$?")
    terminal.shows("agent >")
    terminal.type(query, "")
    terminal.matches(r"^\W*1/\d+ ")  # the counter, when the filter is applied
    terminal.press(*keys)


def started(agents: Agents, terminal: Terminal) -> list[str]:
    text = terminal.wait(
        lambda: agents.started.read_text() if agents.started.exists() else "", "nothing started"
    )
    return text.splitlines()


@pytest.mark.parametrize("key", ["Enter", "C-t", "C-v"])
def test_resume_in_the_folder_of_the_session(agents: Agents, terminal: Terminal, key: str) -> None:
    agents.claude("s1", said("fix the parser", cwd=str(agents.work)))
    agents.cline("s2")
    choose(terminal, "parser", key)
    assert started(agents, terminal)[:2] == [str(agents.work), "claude --resume s1"]


@pytest.mark.parametrize("key", ["Enter", "C-t", "C-v"])
@pytest.mark.parametrize("name", ["#Work", "a#{pid}b", "x#(touch ran)", "it's $HOME"])
def test_folder_name_is_taken_literally(
    agents: Agents, terminal: Terminal, name: str, key: str
) -> None:
    folder = agents.home / name
    folder.mkdir()
    agents.claude("s1", said("odd one", cwd=str(folder)))
    choose(terminal, "odd one", key)
    assert started(agents, terminal)[0] == str(folder)
    assert not list(agents.home.rglob("ran"))


def test_agent_gets_the_usual_signals(agents: Agents, terminal: Terminal) -> None:
    agents.program("claude", "[ $1 ] && exec echo '[]'; grep SigIgn /proc/self/status")
    terminal.type("grep SigIgn /proc/self/status")
    usual = terminal.matches(r"^SigIgn:\s\w+")
    choose(terminal, "new claude", "Enter")
    terminal.shows("status=")
    assert terminal.screen().count(usual) == 2


@pytest.mark.parametrize(("key", "windows", "panes"), [("C-t", 2, 1), ("C-v", 1, 2)])
def test_new_window_or_split(
    agents: Agents, terminal: Terminal, key: str, windows: int, panes: int
) -> None:
    agents.program("cline", "[ $1 = history ] && exec echo '[]'; exec sleep 30")
    choose(terminal, "new cline", key)
    terminal.shows("status=0")
    counts = terminal.run("display-message", "-p", "-t", ":0", "#{session_windows} #{window_panes}")
    assert counts.split() == [str(windows), str(panes)]


@pytest.mark.parametrize("key", ["Enter", "C-t"])
def test_agent_gets_the_storage_folder_of_the_shell(
    agents: Agents, terminal: Terminal, key: str
) -> None:
    terminal.type("export CLAUDE_CONFIG_DIR=$HOME/other")
    choose(terminal, "new claude", key)
    assert started(agents, terminal) == [str(agents.home), "claude", f"{agents.home}/other"]


def test_storage_folder_that_is_not_set_stays_so(agents: Agents, terminal: Terminal) -> None:
    choose(terminal, "new claude", "C-t")
    assert started(agents, terminal)[2] == "unset"


def test_row_of_an_open_session(agents: Agents, terminal: Terminal) -> None:
    agents.claude_runs("s1")
    agents.claude("s1", said("one\ttwo\nthree", cwd=str(agents.home / "x")))
    terminal.type(str(COMMAND))
    screen = terminal.shows("one two three")
    [row] = [line for line in screen.splitlines() if "one two" in line and "claude" in line]
    assert "●" in row
    assert "~/x" in row


def test_preview_shows_the_conversation(agents: Agents, terminal: Terminal) -> None:
    agents.cline("s1", ("user", "the question"), ("assistant", "the answer"))
    choose(terminal, "title", "")
    terminal.shows("the answer")


def refused(agents: Agents, terminal: Terminal, query: str, key: str = "Enter") -> str:
    choose(terminal, query, key)
    screen = terminal.shows("status=1")
    assert not agents.started.exists()
    return screen


def test_open_session_is_not_opened_again(agents: Agents, terminal: Terminal) -> None:
    agents.claude_runs("s1")
    agents.claude("s1", said("busy one", cwd=str(agents.work)))
    assert "already open in another terminal: busy one" in refused(agents, terminal, "busy")


def test_folder_that_is_gone(agents: Agents, terminal: Terminal) -> None:
    agents.claude("s1", said("lost one", cwd="/gone"))
    assert "the folder of this session is gone: /gone" in refused(agents, terminal, "lost", "C-t")


def test_id_that_is_an_option(agents: Agents, terminal: Terminal) -> None:
    agents.cline("--yolo")
    assert "not the id of a session: --yolo" in refused(agents, terminal, "title")


def test_cancel(agents: Agents, terminal: Terminal) -> None:
    assert "agent-sessions:" not in refused(agents, terminal, "new claude", "Escape")


def test_window_without_tmux(agents: Agents, terminal: Terminal) -> None:
    terminal.type("unset TMUX")
    assert "needs tmux" in refused(agents, terminal, "new claude", "C-t")


def test_failed_agent_is_named_in_the_list(agents: Agents, terminal: Terminal) -> None:
    agents.program("cline", "exit 9")
    terminal.type(str(COMMAND))
    terminal.shows("cline: sessions missing, `cline history` failed with exit status 9")
