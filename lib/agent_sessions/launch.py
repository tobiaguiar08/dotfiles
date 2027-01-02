"""Start an agent in this terminal, or in a new tmux window or pane."""

import os
import signal
import subprocess
from collections.abc import Mapping, Sequence
from enum import Enum
from pathlib import Path

from agent_sessions.session import AgentError


class Place(Enum):
    HERE = ()
    WINDOW = ("new-window",)
    SPLIT = ("split-window", "-v")


def launch(
    command: Sequence[str],
    folder: str,
    place: Place,
    variables: Sequence[str],
    env: Mapping[str, str],
) -> None:
    """Does not return for Place.HERE."""
    if not Path(folder).is_dir():
        # tmux would start in the home folder without a word.
        raise AgentError(f"the folder of this session is gone: {folder}")
    if place is Place.HERE:
        os.chdir(folder)
        # Python ignores these, and the agent and its children would inherit that.
        for number in (signal.SIGPIPE, signal.SIGXFSZ):
            signal.signal(number, signal.SIG_DFL)
        try:
            os.execvpe(command[0], list(command), {**env, "PWD": folder})
        except OSError as err:
            raise AgentError(f"{command[0]} does not start: {err.strerror}") from err
    if "TMUX" not in env:
        raise AgentError("a new window or split needs tmux. Enter opens the session here")
    # A new pane gets the environment of the tmux server; only PATH comes from here.
    passed = [f"{name}={env[name]}" for name in variables if name in env]
    # tmux expands #{...} in a folder, and runs #(...).
    literal = folder.replace("#", "##")
    result = subprocess.run(
        ["tmux", *place.value, "-c", literal, "env", *passed, *command],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise AgentError(f"tmux: {text_of(result)}")


def text_of(result: subprocess.CompletedProcess[str]) -> str:
    return result.stderr.strip() or f"exit status {result.returncode}"
