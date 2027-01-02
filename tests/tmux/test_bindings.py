"""The keys of the installed tmux.conf."""

import shutil
from pathlib import Path

import pytest

from support.terminal import Terminal
from support.tmux import COMMAND, Tmux, tty

CONFIG = Path(__file__).parents[2] / "tmux/tmux.conf"


@pytest.fixture
def servers(tmux: Tmux) -> None:
    """The server `here` has the real configuration, without plugins."""
    tmux.home_program(".tmux/plugins/tpm/tpm", "")
    tmux.home_program(".local/bin/tmux-windows", f'exec {COMMAND} "$@"')
    tmux.start("here", "work", config=str(CONFIG))
    tmux.start("there", "far")


@pytest.fixture
def terminal(tmux: Tmux, servers: None) -> Terminal:
    return tmux.attached("here", "work")


@pytest.mark.skipif(not shutil.which("fzf"), reason="fzf is not installed")
def test_prefix_in_the_search_is_not_for_tmux(tmux: Tmux, terminal: Terminal) -> None:
    tmux.real_fzf()
    terminal.press("C-Space", "w")
    terminal.shows("window >")
    terminal.press("C-Space", "w")
    terminal.shows("window > w")
    terminal.press("Escape")
    tmux.wait(lambda: "window >" not in terminal.screen(), "the search is still there")


def test_w_moves_the_terminal_that_got_the_key(tmux: Tmux, terminal: Terminal) -> None:
    other = tmux.attached("here", "work")
    tmux.choose("far:0")
    terminal.press("C-Space", "w")
    assert tmux.arrives(terminal, "there") == "far:0"
    assert tmux.places("here") == {tty(other): "work:1"}


def test_w_opens_the_tree_without_the_command(tmux: Tmux, terminal: Terminal) -> None:
    (tmux.home / ".local/bin/tmux-windows").unlink()
    terminal.press("C-Space", "w")
    tmux.wait(lambda: mode(tmux) == "tree-mode", "no tree")


def test_shift_w_opens_the_tree(tmux: Tmux, terminal: Terminal) -> None:
    terminal.press("C-Space", "W")
    tmux.wait(lambda: mode(tmux) == "tree-mode", "no tree")


def mode(tmux: Tmux) -> str:
    return tmux.show("here", "work", "#{pane_mode}")
