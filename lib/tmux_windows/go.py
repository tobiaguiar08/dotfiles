"""Bring the terminal to a window: switch, move to another server, or attach."""

import os
import shlex
import signal
import termios
import tty
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from terminal import text
from tmux_windows.servers import TmuxError, Window, ask, command, one_line

# When tmux ends a session that loses its last terminal, by the value of
# destroy-unattached and the number of sessions in its group (0 without one).
_ENDS: dict[str, Callable[[int], bool]] = {
    "on": lambda group: True,
    "keep-last": lambda group: group > 1,
    "keep-group": lambda group: group != 1,
}
_KEEP, _END = "k", "d"


@dataclass(frozen=True, slots=True)
class Ending:
    """A session that ends when the terminal leaves it."""

    session: str
    name: str
    programs: tuple[str, ...]


def attach(window: Window) -> None:
    """Does not return."""
    _check(window)
    # Python ignores these, and tmux would inherit that.
    for number in (signal.SIGPIPE, signal.SIGXFSZ):
        signal.signal(number, signal.SIG_DFL)
    arguments = command(window.socket, "attach-session", "-t", window.target)
    os.execvp(arguments[0], arguments)


def go(own: Path, client: str, window: Window) -> None:
    """Move a terminal that is attached to the server `own`."""
    ending = _ending(own, client, window)
    answer = ""
    while ending:
        answer = _question(ending)
        if answer not in (_KEEP, _END):
            return
        # The question can have been open for a while. An answer counts only
        # for what it showed.
        before, ending = ending, _ending(own, client, window)
        if ending == before:
            break
    _check(window)
    if ending and answer == _KEEP:
        ask(own, "set-option", "-t", ending.session, "destroy-unattached", "off")
    if window.socket == own:
        ask(own, "switch-client", "-c", client, "-t", window.target)
    else:
        ask(own, "detach-client", "-t", client, "-E", _hop(window))


def _check(window: Window) -> None:
    # tmux takes another window of the session when this one is gone.
    found = ask(
        window.socket, "display-message", "-p", "-t", window.target, "#{session_id}:#{window_id}"
    )
    if found != window.target:
        raise TmuxError(f"the window {window.session_name}:{window.index} is gone")


def _hop(window: Window) -> str:
    """What the terminal runs instead of its tmux. Without a shell at the end it would close."""
    attach = command(window.socket, "attach-session", "-t", window.target)
    problem = text.line(f"tmux on {window.socket} ended or cannot be reached. This is a new shell.")
    return (
        f"{shlex.join(attach)}"
        f" || {{ printf '%s\\n' {shlex.quote(problem)}; exec \"${{SHELL:-sh}}\"; }}"
    )


def _ending(own: Path, client: str, window: Window) -> Ending | None:
    """The session that ends when the terminal goes to the window, if any."""
    # With the colon, tmux does not look for a window with this name.
    found = ask(
        own,
        "display-message",
        "-p",
        "-t",
        f"{client}:",
        "#{session_id}\t#{session_attached}\t#{session_group_size}\t#{destroy-unattached}"
        "\t" + one_line("session_name"),
    )
    session, attached, group, rule, name = found.split("\t")
    if not session:
        raise TmuxError(f"the terminal {client} has left tmux on {own}")
    stays = window.socket == own and window.session == session
    ends = _ENDS.get(rule, lambda group: False)(int(group or 0))
    if stays or int(attached) > 1 or not ends:
        return None
    programs = ask(own, "list-panes", "-s", "-t", session, "-F", one_line("pane_current_command"))
    return Ending(session, name, tuple(sorted(set(programs.split("\n")))))


def _question(ending: Ending) -> str:
    running = text.line(", ".join(ending.programs))
    lines = (
        f"Leaving ends the session {text.line(ending.name)}. It runs: {running}",
        "",
        f"  {_KEEP}  keep it running, and go",
        f"  {_END}  let it end, and go",
        "  any other key: stay here",
    )
    # Not stdin, which can be a pipe.
    with Path("/dev/tty").open("r+b", buffering=0) as terminal:
        before = termios.tcgetattr(terminal)
        single_keys = termios.tcgetattr(terminal)
        tty.cfmakecbreak(single_keys)
        # Ctrl-C is one of the other keys, and not the end of the shell around.
        single_keys[tty.LFLAG] &= ~termios.ISIG
        # The flush drops keys that were typed before the question was there.
        termios.tcsetattr(terminal, termios.TCSAFLUSH, single_keys)
        try:
            terminal.write(("\n".join(lines) + "\n").encode())
            return terminal.read(1).decode(errors="replace")
        finally:
            termios.tcsetattr(terminal, termios.TCSAFLUSH, before)
