"""A terminal inside a pane is not offered the server of that pane."""

import pytest

from support.tmux import COMMAND, Tmux

ATTACH = "env -u TMUX tmux -L {} attach -t {}"


def attach_inside(tmux: Tmux, pane: tuple[str, str], server: str, session: str) -> str:
    """Attach in the pane of another server. Return the name of the terminal."""
    return attach_with(tmux, pane, server, ATTACH.format(server, session))


def attach_with(tmux: Tmux, pane: tuple[str, str], server: str, command: str) -> str:
    before = set(tmux.places(server))
    tmux.type(*pane, command)
    tmux.wait(lambda: set(tmux.places(server)) > before, "not attached")
    [name] = set(tmux.places(server)) - before
    return name


@pytest.fixture(autouse=True)
def servers(tmux: Tmux) -> None:
    for server in ("here", "middle", "outer"):
        tmux.start(server, f"in-{server}")


def offered(tmux: Tmux) -> list[str]:
    return sorted(row.split()[-4] for row in tmux.wait_for_rows())


def test_server_around_the_terminal(tmux: Tmux) -> None:
    client = attach_inside(tmux, ("outer", "in-outer"), "here", "in-here")
    tmux.find(client)
    assert offered(tmux) == ["in-here:0", "in-middle:0"]
    assert "Left out: outer, this terminal is inside it" in tmux.arguments


def test_server_around_the_server_around(tmux: Tmux) -> None:
    attach_inside(tmux, ("outer", "in-outer"), "middle", "in-middle")
    client = attach_inside(tmux, ("middle", "in-middle"), "here", "in-here")
    tmux.find(client)
    assert offered(tmux) == ["in-here:0"]


def test_terminal_behind_another_terminal(tmux: Tmux) -> None:
    command = f'script -qc "{ATTACH.format("here", "in-here")}" /dev/null'
    client = attach_with(tmux, ("outer", "in-outer"), "here", command)
    tmux.find(client)
    assert offered(tmux) == ["in-here:0", "in-middle:0"]


def test_pane_in_two_sessions(tmux: Tmux) -> None:
    tmux.run("middle", "new-session", "-d", "-s", "second", "sh")
    tmux.run("middle", "link-window", "-s", "in-middle:0", "-t", "second:7")
    attach_inside(tmux, ("outer", "in-outer"), "middle", "second")
    client = attach_inside(tmux, ("middle", "in-middle"), "here", "in-here")
    tmux.find(client)
    assert offered(tmux) == ["in-here:0"]


def test_session_that_already_shows_itself(tmux: Tmux) -> None:
    client = attach_inside(tmux, ("here", "in-here"), "here", "in-here")
    tmux.find(client)
    assert offered(tmux) == ["in-middle:0", "in-outer:0"]


def test_shell_in_a_pane_that_does_not_know_of_tmux(tmux: Tmux) -> None:
    tmux.type("outer", "in-outer", f"unset TMUX; {COMMAND}")
    assert offered(tmux) == ["in-here:0", "in-middle:0"]
