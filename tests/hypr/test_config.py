"""Which config is verified, by which program, and how its errors are read."""

import os
from pathlib import Path

import pytest

from axi.command import CommandError
from hypr_axi.config import config_file, errors_loaded, errors_on_disk, verify
from hypr_axi.connection import Hyprland
from support.hyprland import Session

_HEADER = "echo '======== Config parsing result:'; echo"

# Printed by Hyprland 0.57.2. The running one sends the same lines without tabs.
_MISSING_MODULE = """\
/c/hyprland.lua:2: module 'nothere' not found:
\tno field package.preload['nothere']
\tno file '/c/nothere.lua'
stack traceback:
\t[C]: in global 'require'
\t/c/hyprland.lua:2: in main chunk
"""
_CALL = """\
/c/hyprland.lua:2: attempt to call a nil value (field 'nofunc')
stack traceback:
\t/c/hyprland.lua:2: in main chunk
/c/rules.lua:9: hl.window_rule: unknown field 'x'
"""


def program(directory: Path, script: str) -> Path:
    path = directory / "exe"
    path.write_text(f"#!/bin/sh\n{script}\n")
    path.chmod(0o755)
    return path


def process(directory: Path, *arguments: str, **variables: str) -> Path:
    """What /proc shows of a Hyprland that was started like this."""
    texts = [f"{name}={value}" for name, value in variables.items()]
    (directory / "cmdline").write_bytes(b"\0".join(map(os.fsencode, ["Hyprland", *arguments, ""])))
    (directory / "environ").write_bytes(b"\0".join(map(os.fsencode, [*texts, ""])))
    return directory


def test_process_is_the_one_behind_the_socket(session: Session) -> None:
    assert Hyprland(session.path).process() == Path("/proc", str(os.getpid()))


def test_program_and_file_of_the_running_hyprland(
    session: Session, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    program(tmp_path, f'{_HEADER}; echo "asked: $*"; exit 1')
    process(tmp_path, "-c", "/c/other.lua")
    monkeypatch.setattr(Hyprland, "process", lambda _: tmp_path)
    assert errors_on_disk(Hyprland(session.path)) == ["asked: --verify-config -c /c/other.lua"]


@pytest.mark.parametrize(
    ("version", "name"), [((0, 53, 3), "hyprland.conf"), ((0, 57, 2), "hyprland.lua")]
)
def test_default_file(tmp_path: Path, version: tuple[int, ...], name: str) -> None:
    # The home of Hyprland, not that of the caller.
    started = process(
        tmp_path, "--watchdog-fd", "4", HOME="/home/x", XDG_CONFIG_HOME="/home/x/.config"
    )
    assert config_file(started, version) == Path("/home/x/.config/hypr") / name


@pytest.mark.parametrize("option", ["-c", "--config"])
def test_file_relative_to_the_directory_of_hyprland(tmp_path: Path, option: str) -> None:
    started = process(tmp_path, option, "my.lua", HYPRLAND_CONFIG="/ignored")
    assert config_file(started, (0, 57)) == tmp_path / "cwd/my.lua"


def test_file_name_that_is_not_utf8(tmp_path: Path) -> None:
    started = process(tmp_path, "-c", "/c/\udcff.lua")
    assert config_file(started, (0, 57)) == Path("/c/\udcff.lua")


@pytest.mark.parametrize("name", ["HYPRLAND_CONFIG", "XDG_CONFIG_HOME"])
def test_config_that_a_variable_moves_is_not_guessed(tmp_path: Path, name: str) -> None:
    with pytest.raises(CommandError, match=f"{name} is set"):
        config_file(process(tmp_path, **{name: "/elsewhere"}), (0, 57))


def test_verified_config(tmp_path: Path) -> None:
    good = program(tmp_path, f"{_HEADER}; echo config ok")
    assert verify(good, Path("a.lua")) == []


@pytest.mark.parametrize(
    ("report", "errors"),
    [
        (_MISSING_MODULE, ["/c/hyprland.lua:2: module 'nothere' not found:"]),
        (
            _CALL,
            [
                "/c/hyprland.lua:2: attempt to call a nil value (field 'nofunc')",
                "/c/rules.lua:9: hl.window_rule: unknown field 'x'",
            ],
        ),
        ("stack traceback:\n", ["stack traceback:"]),
    ],
)
def test_one_mistake_is_one_error(
    session: Session, tmp_path: Path, report: str, errors: list[str]
) -> None:
    (tmp_path / "report").write_text(report)
    bad = program(tmp_path, f"echo noise; {_HEADER}; cat {tmp_path}/report; exit 1")
    assert verify(bad, Path("a.lua")) == errors
    session.answers["j/configerrors"] = [line.strip() for line in report.splitlines()]
    assert errors_loaded(Hyprland(session.path)) == errors


@pytest.mark.parametrize(
    "script", ["exit 0", "exit 2", "echo crashed; exit 134", f"{_HEADER}; exit 1"]
)
def test_no_result_is_not_a_good_config(tmp_path: Path, script: str) -> None:
    with pytest.raises(CommandError, match="cannot verify"):
        verify(program(tmp_path, script), Path("a.lua"))
