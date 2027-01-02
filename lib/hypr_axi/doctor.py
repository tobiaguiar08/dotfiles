"""Find what is wrong with the desktop, each with the way to correct it."""

import subprocess
from collections import defaultdict
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from axi.command import CommandError
from hypr_axi.binds import Bind, read_binds
from hypr_axi.config import errors_loaded
from hypr_axi.connection import Hyprland

_TIMEOUT = 20


@dataclass(frozen=True, slots=True)
class Problem:
    area: str
    problem: str
    fix: str


def diagnose(
    hyprland: Hyprland, repository: Path, find_errors: Callable[[Hyprland], Sequence[str]]
) -> list[Problem]:
    checks: dict[str, Callable[[], list[Problem]]] = {
        "config": lambda: _config(hyprland, find_errors),
        "binds": lambda: duplicates(read_binds(hyprland)),
        "install": lambda: _install(repository),
        "user-idle": lambda: _user_idle(repository),
    }
    with ThreadPoolExecutor() as pool:
        results = {area: pool.submit(check) for area, check in checks.items()}
    problems: list[Problem] = []
    for area, result in results.items():
        try:
            problems += result.result()
        except CommandError as err:
            # One check that cannot run must neither hide the others nor pass.
            problems.append(Problem(area, f"not checked: {err}", "Correct this and run it again"))
    return problems


def _config(hyprland: Hyprland, find_errors: Callable[[Hyprland], Sequence[str]]) -> list[Problem]:
    on_disk = find_errors(hyprland)
    loaded = [error for error in errors_loaded(hyprland) if error not in on_disk]
    return [
        *(Problem("config", error, "Edit this file, then `hypr-axi reload`") for error in on_disk),
        *(
            Problem("config", f"{error} (loaded, not on disk)", "Run `hypr-axi reload`")
            for error in loaded
        ),
    ]


def duplicates(binds: Sequence[Bind]) -> list[Problem]:
    """Hyprland runs every binding of a key, not only the last one."""
    groups: dict[object, list[Bind]] = defaultdict(list)
    for bind in binds:
        key = (bind.combination.modifiers, bind.combination.xkb_name)
        groups[key, bind.submap, bind.release, bind.long_press].append(bind)
    return [
        Problem(
            "binds",
            f"{group[0].combination} runs {len(group)} bindings: "
            + "; ".join(bind.label for bind in group),
            "Remove one in hypr/config/keybindings.lua",
        )
        for group in groups.values()
        if len(group) > 1
    ]


def _install(repository: Path) -> list[Problem]:
    script = repository / "install.sh"
    status, output = _run([str(script), "--dry-run"])
    if status not in (0, 1):
        raise CommandError(f"install.sh --dry-run exited with {status}")
    fixes = {
        "link": f"Run {script}",
        "conflict": f"Move the file away, then run {script}",
        "missing": "Install it",
        "outdated": "Update it",
    }
    lines = output.splitlines()
    look = f"Run {script} --dry-run"
    problems = []
    for line in lines:
        kind = line.split(":")[0].split(" ")[0]
        if kind in fixes:
            text = line if kind != "link" else f"not linked yet, {line}"
            problems.append(Problem("install", text, fixes[kind]))
        elif line != "links unchanged":
            problems.append(Problem("install", f"unknown message: {line}", look))
    # Any shell script also exits with 1 when it stops half way.
    if (status == 1) != any(line.startswith("conflict:") for line in lines) or not lines:
        problems.append(Problem("install", "not checked: it stopped early", look))
    return problems


def _user_idle(repository: Path) -> list[Problem]:
    status, output = _run([str(repository / "tools/focus/user-idle"), "wait", "--timeout", "0"])
    if status == 0 or (status == 1 and "in use" in output):
        return []
    if status != 3:
        raise CommandError(f"user-idle exited with {status}")
    return [Problem("user-idle", output.strip(), "Restart hypridle, then pause input once")]


def _run(command: Sequence[str]) -> tuple[int, str]:
    try:
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            timeout=_TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as err:
        raise CommandError(str(err)) from err
    return result.returncode, result.stdout
