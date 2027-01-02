"""Where the terminal is after a choice."""

import pytest

from support.terminal import Terminal
from support.tmux import COMMAND, Tmux, tty


def test_window_of_this_server(tmux: Tmux, terminal: Terminal) -> None:
    tmux.run("here", "new-session", "-d", "-s", "second", "sh")
    tmux.run("here", "new-window", "-d", "-t", "second:3", "sh")
    tmux.choose("second:3")
    assert tmux.find(tty(terminal)).status == 0
    assert tmux.places("here") == {tty(terminal): "second:3"}


def test_window_of_another_server(tmux: Tmux, terminal: Terminal) -> None:
    tmux.run("there", "new-window", "-d", "-t", "far:3", "sh")
    tmux.choose("far:3")
    assert tmux.find(tty(terminal)).status == 0
    assert tmux.arrives(terminal, "there") == "far:3"


def test_other_terminals_stay(tmux: Tmux, terminal: Terminal) -> None:
    other = tmux.attached("here", "work")
    tmux.choose("far:0")
    tmux.find(tty(terminal))
    tmux.arrives(terminal, "there")
    assert tmux.places("here") == {tty(other): "work:0"}


def test_shell_outside_of_tmux(tmux: Tmux) -> None:
    tmux.start("there", "far")
    tmux.run("there", "new-window", "-d", "-t", "far:3", "sh")
    tmux.choose("far:3")
    terminal = tmux.terminal()
    terminal.type(str(COMMAND))
    assert tmux.arrives(terminal, "there") == "far:3"


def test_shell_in_a_pane(tmux: Tmux, terminal: Terminal) -> None:
    tmux.choose("far:0")
    terminal.type(str(COMMAND))
    assert tmux.arrives(terminal, "there") == "far:0"


def test_shell_in_a_pane_that_two_terminals_show(tmux: Tmux, terminal: Terminal) -> None:
    other = tmux.attached("here", "work")
    tmux.choose("far:0")

    def last_active() -> bool:
        other.press("Space")
        return active(tmux, other) > active(tmux, terminal)

    tmux.wait(last_active, "the other terminal is not the last active one")
    other.type(str(COMMAND))
    tmux.arrives(other, "there")
    assert tmux.places("here") == {tty(terminal): "work:0"}


def active(tmux: Tmux, terminal: Terminal) -> int:
    """In seconds, as tmux counts."""
    lines = tmux.run("here", "list-clients", "-F", "#{client_name} #{client_activity}")
    return int(dict(line.split() for line in lines.splitlines())[tty(terminal)])


def test_nothing_chosen(tmux: Tmux, terminal: Terminal) -> None:
    result = tmux.find(tty(terminal))
    assert (result.status, result.errors) == (0, "")
    assert tmux.places("here") == {tty(terminal): "work:0"}


@pytest.mark.parametrize("name", ["it's #{pid} $HOME", 'a";b', "#(x)"])
def test_socket_name_is_taken_literally(tmux: Tmux, terminal: Terminal, name: str) -> None:
    tmux.start(name, "odd")
    tmux.choose("odd:0")
    tmux.find(tty(terminal))
    assert tmux.arrives(terminal, name) == "odd:0"


@pytest.mark.parametrize("server", ["here", "there"])
def test_window_that_ended_while_the_list_was_open(
    tmux: Tmux, terminal: Terminal, server: str
) -> None:
    tmux.run(server, "new-session", "-d", "-s", "short", "-n", "one", "sh")
    tmux.run(server, "new-window", "-d", "-t", "short:5", "sh")
    tmux.meanwhile(f"env -u TMUX tmux -L {server} kill-window -t short:5")
    tmux.choose("short:5")
    result = tmux.find(tty(terminal))
    assert (result.status, result.errors) == (
        1,
        "tmux-windows: the window short:5 is gone\nEsc closes this.\n",
    )
    assert tmux.places("here") == {tty(terminal): "work:0"}


def test_server_that_ended_while_the_list_was_open(tmux: Tmux, terminal: Terminal) -> None:
    tmux.meanwhile("env -u TMUX tmux -L there kill-server")
    tmux.choose("far:0")
    result = tmux.find(tty(terminal))
    assert f"tmux on {tmux.sockets}/there has ended" in result.errors
    assert tmux.places("here") == {tty(terminal): "work:0"}


# echo would take the end of this name for a colour.
LATE = r"late\033[31m"


@pytest.fixture
def arrived_late(tmux: Tmux) -> Terminal:
    """A terminal on its way to a server that ended a moment ago."""
    tmux.start("here", "work")
    tmux.start(LATE, "far")
    (tmux.home / ".tmux.conf").write_text("run-shell 'touch ~/started'\n")
    terminal = tmux.terminal()
    terminal.type(f"PATH={tmux.ends_first(LATE)}:$PATH")
    # Without a shell below, as in a terminal that was opened with tmux.
    terminal.type("exec tmux -L here attach")
    tmux.arrives(terminal, "here")
    tmux.choose("far:0")
    tmux.find(tty(terminal))
    return terminal


def test_terminal_that_cannot_arrive_gets_a_shell(tmux: Tmux, arrived_late: Terminal) -> None:
    arrived_late.shows("This is a new shell.")
    arrived_late.type("echo still''here")
    arrived_late.shows("stillhere")


def test_terminal_that_cannot_arrive_names_the_server(tmux: Tmux, arrived_late: Terminal) -> None:
    arrived_late.shows(f"tmux on {tmux.sockets}/{LATE} ended or cannot be reached.")


def test_no_server_is_started(tmux: Tmux, arrived_late: Terminal) -> None:
    arrived_late.shows("This is a new shell.")
    assert not (tmux.home / "started").exists()


def test_terminal_that_is_not_there(tmux: Tmux, terminal: Terminal) -> None:
    result = tmux.find("/dev/nothing")
    assert (result.status, "no terminal found" in result.errors) == (1, True)
