import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest

from support.hyprland import Computer, Session


@pytest.fixture
def computer() -> Iterator[Computer]:
    # Not tmp_path: the path of a socket has at most 107 characters.
    with tempfile.TemporaryDirectory() as directory:
        computer = Computer(Path(directory))
        yield computer
        computer.close()


@pytest.fixture
def session(computer: Computer) -> Session:
    return computer.start("one")
