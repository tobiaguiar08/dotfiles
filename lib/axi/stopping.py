"""Clean up also when the command is stopped, as the shell of an agent does after a while."""

import signal
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def cleaned_up() -> Iterator[None]:
    """Inside, a signal to stop raises SystemExit, so that `finally` clauses run."""

    def stop(number: int, _frame: object) -> None:
        raise SystemExit(128 + number)

    previous = {number: signal.signal(number, stop) for number in (signal.SIGTERM, signal.SIGHUP)}
    try:
        yield
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)
