"""Run a command that prints one TOON document, also when it fails.

Exit status: 0 success, 1 error, 2 wrong usage.
"""

import argparse
import signal
import sys
import traceback
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import NoReturn, override

from axi import toon

TEXT_LIMIT = 500


class CommandError(Exception):
    """A failure the caller can act on.

    `help` holds commands that fix it, `data` what is known all the same.
    """

    status = 1

    def __init__(
        self, message: str, help: Sequence[str] = (), data: toon.Document | None = None
    ) -> None:
        super().__init__(message)
        self.help = help
        self.data = data or {}


class UsageError(CommandError):
    status = 2


class Parser(argparse.ArgumentParser):
    """Rejects what it does not know, and lists the valid flags."""

    def __init__(self, **options: object) -> None:
        settings = {
            "allow_abbrev": False,
            "formatter_class": argparse.RawDescriptionHelpFormatter,
            **options,
        }
        super().__init__(**settings)  # type: ignore[arg-type]
        # Python 3.14 colours the help, also in a pipe when FORCE_COLOR is set.
        self.color = False

    # A subcommand passes unknown arguments up, where the flags of the whole
    # program would be listed instead of its own.
    @override
    def parse_known_args(self, args=None, namespace=None):  # type: ignore[no-untyped-def]
        parsed, unknown = super().parse_known_args(args, namespace)
        if unknown:
            self.error(f"unknown argument {unknown[0]}")
        return parsed, unknown

    @override
    def error(self, message: str) -> NoReturn:
        flags = [action.option_strings[-1] for action in self._actions if action.option_strings]
        raise UsageError(message, [f"valid flags for `{self.prog}`: {', '.join(flags)}"])


def run(command: Callable[[Sequence[str]], toon.Document]) -> NoReturn:
    # End quietly when the reader closes the pipe, as `head` does.
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    try:
        document, status = command(sys.argv[1:]), 0
    except CommandError as err:
        help_lines = {"help": err.help} if err.help else {}
        document, status = {"error": str(err), **err.data, **help_lines}, err.status
    except Exception as err:
        traceback.print_exc()
        document, status = {"error": f"internal error: {type(err).__name__}"}, 1
    print(toon.encode(document))
    sys.exit(status)


def identity(description: str) -> toon.Document:
    """The lines that open the view without arguments."""
    path = Path(sys.argv[0]).absolute()
    home = Path.home()
    shown = f"~/{path.relative_to(home)}" if path.is_relative_to(home) else str(path)
    return {"bin": shown, "description": description}


def select(rows: Sequence[toon.Row], fields: Sequence[str]) -> list[toon.Row]:
    return [{name: row[name] for name in fields} for row in rows]


def extra_fields(available: Sequence[str]) -> Callable[[str], list[str]]:
    """An argparse type for `--fields a,b`, added to the default fields."""

    def parse(text: str) -> list[str]:
        names = list(dict.fromkeys(text.split(",")))
        for name in names:
            if name not in available:
                raise argparse.ArgumentTypeError(
                    f"unknown field {name!r}, available: {', '.join(available)}"
                )
        return names

    return parse


def not_empty(text: str) -> str:
    # Mostly an unset shell variable. Taking it as "no filter" would be wrong.
    if not text:
        raise argparse.ArgumentTypeError("the value is empty")
    return text


def positive(text: str) -> int:
    if not (text.isascii() and text.isdigit() and int(text) > 0):
        raise argparse.ArgumentTypeError(f"{text!r} is not a number above 0")
    return int(text)


def shorten(text: str) -> str:
    if len(text) <= TEXT_LIMIT:
        return text
    return f"{text[:TEXT_LIMIT]}... (truncated, {len(text)} chars total)"
