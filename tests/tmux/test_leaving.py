"""Leaving a session that ends with its last terminal."""

from collections.abc import Callable

import pytest

from support.terminal import Terminal
from support.tmux import Tmux, tty

QUESTION = "Leaving ends the session"

Work = Callable[[str, int], Terminal]


@pytest.fixture
def work(tmux: Tmux) -> Work:
    """A terminal on `work`, by the value of destroy-unattached and the size of its group."""

    def attach(rule: str, group: int) -> Terminal:
        tmux.start("here", "base")
        tmux.start("there", "far")
        shared = [["-t", "group"] for _ in range(group)] or [["-n", "main"]]
        for name, options in zip(("work", "second"), shared, strict=False):
            tmux.run("here", "new-session", "-d", "-s", name, *options)
        # The question names the program, and comes again when that changes.
        tmux.wait_for_shell("here", "work")
        terminal = tmux.attached("here", "work")
        tmux.run("here", "set-option", "-t", "work", "destroy-unattached", rule)
        tmux.choose("far:0")
        return terminal

    return attach


@pytest.mark.parametrize(
    ("rule", "group"),
    [("on", 0), ("on", 1), ("on", 2), ("keep-last", 2), ("keep-group", 0), ("keep-group", 2)],
)
def test_session_that_ends(tmux: Tmux, work: Work, rule: str, group: int) -> None:
    terminal = work(rule, group)
    tmux.popup(terminal)
    terminal.shows(f"{QUESTION} work. It runs: sh")
    terminal.press("d")
    assert tmux.arrives(terminal, "there") == "far:0"
    tmux.wait(lambda: "work" not in tmux.sessions("here"), "the session did not end")


@pytest.mark.parametrize(
    ("rule", "group"),
    [("off", 0), ("keep-last", 0), ("keep-last", 1), ("keep-group", 1)],
)
def test_session_that_stays(tmux: Tmux, work: Work, rule: str, group: int) -> None:
    terminal = work(rule, group)
    tmux.popup(terminal)
    assert tmux.arrives(terminal, "there") == "far:0"
    assert "work" in tmux.sessions("here")


def test_keep_the_session(tmux: Tmux, work: Work) -> None:
    terminal = work("on", 0)
    tmux.popup(terminal)
    terminal.shows(QUESTION)
    terminal.press("k")
    tmux.arrives(terminal, "there")
    assert "work" in tmux.sessions("here")


@pytest.mark.parametrize("key", ["n", "Enter", "Escape", "C-c"])
def test_any_other_key_changes_nothing(tmux: Tmux, work: Work, key: str) -> None:
    terminal = work("on", 0)
    tmux.popup(terminal)
    terminal.shows(QUESTION)
    terminal.press(key)
    tmux.wait(lambda: QUESTION not in terminal.screen(), "the question is still there")
    assert tmux.places("here") == {tty(terminal): "work:0"}
    assert tmux.show("here", "work", "#{destroy-unattached}") == "on"


def test_session_of_this_server(tmux: Tmux, work: Work) -> None:
    terminal = work("on", 0)
    tmux.choose("base:0")
    tmux.popup(terminal)
    terminal.shows(QUESTION)
    terminal.press("k")
    tmux.wait(lambda: tmux.places("here") == {tty(terminal): "base:0"}, "not there")


def test_window_of_the_same_session(tmux: Tmux, work: Work) -> None:
    terminal = work("on", 0)
    tmux.run("here", "new-window", "-d", "-t", "work:5")
    tmux.choose("work:5")
    tmux.popup(terminal)
    tmux.wait(lambda: tmux.places("here") == {tty(terminal): "work:5"}, "not there")


def test_session_with_another_terminal(tmux: Tmux, work: Work) -> None:
    terminal = work("on", 0)
    tmux.attached("here", "work")
    tmux.popup(terminal)
    assert tmux.arrives(terminal, "there") == "far:0"


def test_answer_to_an_old_question_does_not_count(tmux: Tmux, work: Work) -> None:
    terminal = work("on", 0)
    tmux.popup(terminal)
    terminal.shows(f"{QUESTION} work.")
    tmux.run("here", "rename-session", "-t", "work", "changed")
    terminal.press("d")
    terminal.shows(f"{QUESTION} changed.")
    terminal.press("n")
    tmux.wait(lambda: QUESTION not in terminal.screen(), "the question is still there")
    assert tmux.places("here") == {tty(terminal): "changed:0"}


def test_key_typed_before_the_question_does_not_count(tmux: Tmux, work: Work) -> None:
    terminal = work("on", 0)
    tmux.meanwhile("printf typed: >/dev/tty; until [ -e ~/seen ]; do sleep 0.02; done")
    tmux.popup(terminal)
    terminal.shows("typed:")
    terminal.press("d")
    terminal.shows("typed:d")
    (tmux.home / "seen").touch()
    terminal.shows(QUESTION)
    terminal.press("n")
    tmux.wait(lambda: QUESTION not in terminal.screen(), "the question is still there")
    assert tmux.places("here") == {tty(terminal): "work:0"}
