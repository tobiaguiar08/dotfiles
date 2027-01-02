"""The answers of focus-request, and the lock that it needs."""

import fcntl
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from axi.command import CommandError
from hypr_axi import permission


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    (tmp_path / "tools/focus").mkdir(parents=True)
    return tmp_path


def answer(repository: Path, script: str) -> permission.Ask:
    path = repository / "tools/focus/focus-request"
    path.write_text(f"#!/bin/sh\n{script}\n")
    path.chmod(0o755)
    return permission.asking(repository)


def lock_is_free(repository: Path) -> bool:
    with (repository / "focus.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
    return True


def test_lock_is_held_until_the_focus_has_moved(repository: Path) -> None:
    ask = answer(repository, '[ "$1, $2" = "title, detail" ]')
    with ask("title", "detail"):
        assert not lock_is_free(repository)
    assert lock_is_free(repository)


@pytest.mark.parametrize(
    ("status", "message"),
    [(1, "busy"), (2, "exited with 2"), (3, "unknown whether"), (4, "refused"), (127, "127")],
)
def test_anything_but_yes_is_no(repository: Path, status: int, message: str) -> None:
    ask = answer(repository, f"exit {status}")
    with pytest.raises(CommandError, match=f"nothing changed.*{message}"), ask("", ""):
        pytest.fail("the focus would have moved")
    assert lock_is_free(repository)


def test_missing_program_is_no(repository: Path) -> None:
    ask = permission.asking(repository)
    with pytest.raises(CommandError, match="cannot ask"), ask("", ""):
        pytest.fail("the focus would have moved")


def test_another_program_is_first(repository: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(permission, "_QUEUE_PATIENCE", 0.2)
    ask = answer(repository, "exit 0")
    with (repository / "focus.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with pytest.raises(CommandError, match="another program"), ask("", ""):
            pytest.fail("the focus would have moved")


def test_lock_that_cannot_be_opened_is_no(repository: Path) -> None:
    ask = answer(repository, "exit 0")
    (repository / "focus.lock").mkdir()
    with pytest.raises(CommandError, match="nothing changed"), ask("", ""):
        pytest.fail("the focus would have moved")


def test_question_ends_with_the_command(repository: Path) -> None:
    answer(
        repository, 'trap "touch closed; exit 1" TERM; touch asked; while :; do sleep 0.05; done'
    )
    source = (
        "import sys; from pathlib import Path; from hypr_axi.permission import asking\n"
        "with asking(Path(sys.argv[1]))('', ''): pass"
    )
    library = Path(__file__).parents[2] / "lib"
    command = subprocess.Popen(
        [sys.executable, "-c", source, str(repository)],
        cwd=repository,
        env={
            "PYTHONPATH": str(library),
            "XDG_RUNTIME_DIR": str(repository),
            "PATH": "/usr/bin:/bin",
        },
    )
    end = time.monotonic() + 10
    while not (repository / "asked").exists() and time.monotonic() < end:
        time.sleep(0.02)
    command.send_signal(signal.SIGTERM)
    assert command.wait(10) == 128 + signal.SIGTERM
    assert (repository / "closed").exists()
