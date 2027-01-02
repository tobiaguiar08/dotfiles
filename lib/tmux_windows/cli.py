"""Go to a window of any tmux server of this user: choose it from one list.

Type to filter by server, session, window, program or folder. In tmux, the
terminal moves to the window. Outside of tmux, it attaches to it.
"""

import argparse
import os
import signal
import sys
from collections.abc import Sequence
from pathlib import Path

from terminal import text
from tmux_windows import go, nesting, servers, windows
from tmux_windows.servers import Client, Servers, TmuxError


def main(arguments: Sequence[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="tmux-windows",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Only servers in the socket folder of tmux, and the one around, are in the list.\n"
        "Exit status: 0 moved or nothing chosen, 1 error.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--client", metavar="NAME", help="the terminal to move; needed in a popup of tmux"
    )
    parser.add_argument(
        "--preview",
        nargs=2,
        metavar=("SOCKET", "TARGET"),
        help="print the screen of a window and exit; the list uses it",
    )
    options = parser.parse_args(arguments)
    if options.client and "TMUX" not in os.environ:
        parser.error("--client works only inside tmux")
    try:
        if options.preview:
            _preview(*options.preview)
        else:
            _pick(options.client)
    except KeyboardInterrupt:
        return 0
    except (TmuxError, OSError) as err:
        print(f"tmux-windows: {text.block(str(err))}", file=sys.stderr)
        if options.client:
            print("Esc closes this.", file=sys.stderr)
        return 1
    return 0


def _preview(socket: str, target: str) -> None:
    # End quietly when the reader leaves, as fzf does when the selection moves.
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    # Not filtered: tmux itself writes the escape sequences, for the colours.
    print(servers.ask(Path(socket), "capture-pane", "-p", "-e", "-t", target).rstrip())


def _pick(client_name: str | None) -> None:
    found = servers.read(os.environ)
    here = _here(found, client_name)
    around = nesting.enclosing(here[1].pid if here else os.getpid(), found.running)
    names = {server.socket: _name(server.socket) for server in found.running}
    notes = [f"Left out: {problem}" for problem in found.problems.values()]
    notes += [f"Left out: {names[path]}, this terminal is inside it" for path in sorted(around)]
    offered = [
        window
        for server in found.running
        if server.socket not in around
        for window in server.windows
    ]
    if not offered:
        raise TmuxError("\n".join(["there is no tmux window to go to", *notes]))
    own = here[0] if here else None
    program = str(Path(sys.argv[0]).absolute())
    chosen = windows.pick(windows.arrange(offered, own), names, here, notes, [program, "--preview"])
    if chosen is None:
        return
    if here is None:
        go.attach(chosen)
    else:
        go.go(here[0], here[1].name, chosen)


def _here(found: Servers, client_name: str | None) -> tuple[Path, Client] | None:
    """The terminal to move and its server, None outside of tmux."""
    socket = servers.own(os.environ)
    if socket is None:
        return None
    if socket in found.problems:
        raise TmuxError(found.problems[socket])
    for server in found.running:
        if server.socket == socket:
            clients = (
                [client for client in server.clients if client.name == client_name]
                if client_name
                else nesting.viewers(os.getpid(), server)
            )
            if clients:
                return socket, max(clients, key=lambda client: client.activity)
    raise TmuxError(
        f"no terminal found that shows this pane of tmux on {socket}.\n"
        "In a popup, name it with --client. If this is not in tmux, run `unset TMUX` first"
    )


def _name(socket: Path) -> str:
    """What `tmux -L` takes, or the path of a socket in another folder."""
    return socket.name if socket.parent == servers.folder(os.environ) else str(socket)
