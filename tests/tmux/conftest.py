import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

from support.terminal import Terminal
from support.tmux import Tmux


@pytest.fixture
def tmux() -> Iterator[Tmux]:
    # Not tmp_path: the path of a socket has at most 107 characters. A server
    # can still remove its socket while the directory is removed.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
        tmux = Tmux(Path(directory))
        try:
            yield tmux
        finally:
            tmux.close()


@pytest.fixture
def terminal(tmux: Tmux) -> Terminal:
    """On the session `work` of the server `here`. The server `there` has the session `far`."""
    tmux.start("here", "work")
    tmux.start("there", "far")
    return tmux.attached("here", "work")
