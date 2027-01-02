"""Ask whether the keyboard focus may move now. The user may be typing."""

import fcntl
import os
import signal
import subprocess
import time
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path

from axi.command import CommandError

# Takes what to tell the user: a title and a detail. Raises if the answer is no.
Ask = Callable[[str, str], AbstractContextManager[None]]

# Shorter than one question can take: an agent can do something else meanwhile,
# and its shell often stops a command that waits for several minutes.
_QUEUE_PATIENCE = 30.0
_REFUSALS = {
    1: ("nothing changed, the user is busy", "Go on without the focus, or try again later"),
    3: (
        "nothing changed, it is unknown whether the user is typing",
        "Run `hypr-axi doctor` for the reason",
    ),
    4: ("nothing changed, the user refused", "Do not try again"),
}


def asking(repository: Path) -> Ask:
    @contextmanager
    def ask(title: str, detail: str) -> Iterator[None]:
        runtime = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp")
        # The same lock as open-page, held until the focus has moved.
        try:
            file = (runtime / "focus.lock").open("a")
        except OSError as err:
            raise CommandError(f"nothing changed, cannot open focus.lock: {err}") from err
        with file as lock:
            _wait_for(lock.fileno())
            _request(repository / "tools/focus/focus-request", title, detail)
            yield

    return ask


def _wait_for(lock: int) -> None:
    end = time.monotonic() + _QUEUE_PATIENCE
    while True:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError as err:
            if time.monotonic() > end:
                raise CommandError(
                    "nothing changed, another program is waiting for the focus",
                    ["Try again later"],
                ) from err
        time.sleep(0.1)


def _request(program: Path, title: str, detail: str) -> None:
    try:
        process = subprocess.Popen(
            [str(program), title, detail],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            errors="replace",
        )
    except OSError as err:
        raise CommandError(f"nothing changed, cannot ask the user: {err}") from err
    with _take_back_when_stopped(process):
        _, message = process.communicate()
    if process.returncode == 0:
        return
    if process.returncode in _REFUSALS:
        reason, help = _REFUSALS[process.returncode]
        raise CommandError(reason, [help])
    raise CommandError(
        f"nothing changed, focus-request exited with {process.returncode}: {message.strip()}"
    )


@contextmanager
def _take_back_when_stopped(process: subprocess.Popen[str]) -> Iterator[None]:
    """Close the question with this command. Accepting it would do nothing."""

    def stop(number: int, _frame: object) -> None:
        raise SystemExit(128 + number)

    previous = {number: signal.signal(number, stop) for number in (signal.SIGTERM, signal.SIGHUP)}
    try:
        yield
    except BaseException:
        process.terminate()
        process.wait()
        raise
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)
