"""Check the config on disk with the Hyprland that runs, and load it."""

import os
import re
import subprocess
from collections.abc import Callable, Iterable, Sequence
from itertools import pairwise
from pathlib import Path

from axi.command import CommandError
from axi.toon import Document
from hypr_axi.connection import Hyprland

_TIMEOUT = 20
_RESULT = "Config parsing result:"
# What Lua prints below an error: where it looked for a module, and the calls.
_DETAIL = re.compile(r"no (field|file) |stack traceback:|\[C\]: |\.\.\.|.*:[0-9]+: in ")


def errors_loaded(hyprland: Hyprland) -> Sequence[str]:
    return _without_details(hyprland.texts("configerrors"))


def errors_on_disk(hyprland: Hyprland) -> Sequence[str]:
    """What a reload would report. Runs the Lua files, but not in the session."""
    process = hyprland.process()
    # Not the one in PATH: an older release reads another file.
    return verify(process / "exe", config_file(process, hyprland.version()))


def _without_details(lines: Iterable[str]) -> list[str]:
    """One line for each error. Without errors, Hyprland sends one empty text."""
    filled = [line.strip() for line in lines if line.strip()]
    return [line for line in filled if not _DETAIL.match(line)] or filled


def config_file(process: Path, version: tuple[int, ...]) -> Path:
    try:
        arguments = os.fsdecode((process / "cmdline").read_bytes()).split("\0")
        environment = os.fsdecode((process / "environ").read_bytes()).split("\0")
    except OSError as err:
        raise CommandError(f"cannot see how Hyprland was started: {err.strerror}") from err
    for option, value in pairwise(arguments):
        if option in ("-c", "--config"):
            return process / "cwd" / value
    # Its own variables: the caller can have another home.
    variables = dict(item.split("=", 1) for item in environment if "=" in item)
    directory = Path(variables.get("HOME") or Path.home()) / ".config"
    moved = {
        "HYPRLAND_CONFIG": "HYPRLAND_CONFIG" in variables,
        "XDG_CONFIG_HOME": Path(variables.get("XDG_CONFIG_HOME") or directory) != directory,
    }
    for name, is_moved in moved.items():
        if is_moved:
            raise CommandError(f"cannot tell which config Hyprland reads, {name} is set")
    return directory / "hypr" / ("hyprland.lua" if version >= (0, 55) else "hyprland.conf")


def verify(program: Path, config: Path) -> Sequence[str]:
    command = [str(program), "--verify-config", "-c", str(config)]
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, errors="replace", timeout=_TIMEOUT, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as err:
        raise CommandError(f"cannot verify {config}: {err}") from err
    _, found, report = result.stdout.partition(_RESULT)
    errors = _without_details(report.splitlines())
    if found and result.returncode == 0:
        return []
    if found and errors:
        return errors
    raise CommandError(f"cannot verify {config}: Hyprland exited with {result.returncode}")


def reload(hyprland: Hyprland, find_errors: Callable[[Hyprland], Sequence[str]]) -> Document:
    """Load the config, unless it has errors: Hyprland would load the rest of it."""
    errors = find_errors(hyprland)
    if errors:
        raise CommandError(
            "not reloaded, the config has errors",
            ["Correct the files and run `hypr-axi reload` again"],
            {"config_errors": errors},
        )
    hyprland.run("reload")
    errors = errors_loaded(hyprland)
    if errors:
        raise CommandError("reloaded, but with errors", data={"config_errors": errors})
    return {"result": "reloaded", "config_errors": []}
