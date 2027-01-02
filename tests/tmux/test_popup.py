"""The tool in a popup, as a key of tmux opens it."""

import shutil

import pytest

from support.terminal import Terminal
from support.tmux import Tmux


@pytest.mark.skipif(not shutil.which("fzf"), reason="fzf is not installed")
def test_choose_with_fzf(tmux: Tmux, terminal: Terminal) -> None:
    tmux.real_fzf()
    tmux.popup(terminal)
    terminal.shows("window >")
    terminal.type("far", "")
    terminal.matches(r"^\W*1/2 ")  # the counter, when the filter is applied
    terminal.press("Enter")
    assert tmux.arrives(terminal, "there") == "far:0"


def test_error_stays_until_escape(tmux: Tmux, terminal: Terminal) -> None:
    tmux.program("fzf", "exit 2")
    tmux.popup(terminal)
    terminal.shows("fzf failed with exit status 2")
    terminal.shows("Esc closes this.")
    terminal.press("Escape")
    tmux.wait(lambda: "fzf failed" not in terminal.screen(), "the popup is still there")
    terminal.type("echo still''here")
    terminal.shows("stillhere")
