"""Every kind of problem is found, and a check that cannot run never passes."""

from collections.abc import Sequence
from pathlib import Path

import pytest

from hypr_axi.connection import Hyprland
from hypr_axi.doctor import diagnose
from support.hyprland import Computer, Session, bind


class Repository:
    """The scripts that doctor runs, with the output that a test wants."""

    def __init__(self, root: Path) -> None:
        self.root = root
        (root / "tools/focus").mkdir(parents=True)
        self.install("echo links unchanged")
        self.user_idle("echo 'user-idle: still in use' >&2; exit 1")

    def install(self, script: str) -> None:
        self._write("install.sh", script)

    def user_idle(self, script: str) -> None:
        self._write("tools/focus/user-idle", script)

    def _write(self, name: str, script: str) -> None:
        path = self.root / name
        path.write_text(f"#!/bin/sh\n{script}\n")
        path.chmod(0o755)


@pytest.fixture
def repository(tmp_path: Path) -> Repository:
    return Repository(tmp_path)


def problems(
    session: Session, repository: Repository, on_disk: Sequence[str] = ()
) -> list[tuple[str, str]]:
    found = diagnose(Hyprland(session.path), repository.root, lambda _: on_disk)
    return [(item.area, item.problem) for item in found]


def test_no_problem(session: Session, repository: Repository) -> None:
    session.answers["j/binds"] = [bind(8, "B", "browser"), bind(9, "B", "bluetooth")]
    assert problems(session, repository) == []


def test_error_on_disk_is_listed_once(session: Session, repository: Repository) -> None:
    session.answers["j/configerrors"] = ["a.lua:1: wrong", "b.lua:2: corrected meanwhile"]
    assert problems(session, repository, ["a.lua:1: wrong"]) == [
        ("config", "a.lua:1: wrong"),
        ("config", "b.lua:2: corrected meanwhile (loaded, not on disk)"),
    ]


def test_key_with_two_bindings(session: Session, repository: Repository) -> None:
    session.answers["j/binds"] = [bind(8, "slash", "help"), bind(8, "SLASH", "search")]
    assert problems(session, repository) == [
        ("binds", "ALT+slash runs 2 bindings: help; search"),
    ]


@pytest.mark.parametrize("difference", [{"submap": "x"}, {"release": True}, {"longPress": True}])
def test_same_key_at_another_moment_is_fine(
    session: Session, repository: Repository, difference: dict[str, object]
) -> None:
    session.answers["j/binds"] = [bind(8, "B"), {**bind(8, "B"), **difference}]
    assert problems(session, repository) == []


@pytest.mark.parametrize(
    "line",
    [
        "missing for shell: eza bat|batcat",
        "missing: ~/.oh-my-zsh (https://example.org)",
        "outdated: nvim, this config needs 0.12 or later",
    ],
)
def test_problem_of_the_installation(session: Session, repository: Repository, line: str) -> None:
    repository.install(f"echo '{line}'")
    assert problems(session, repository) == [("install", line)]


def test_file_in_the_way(session: Session, repository: Repository) -> None:
    repository.install("echo 'conflict: /x exists' >&2; exit 1")
    assert problems(session, repository) == [("install", "conflict: /x exists")]


def test_link_that_is_not_there_yet(session: Session, repository: Repository) -> None:
    repository.install("echo 'link: /a -> /b'")
    assert problems(session, repository) == [("install", "not linked yet, link: /a -> /b")]


def test_input_state_is_unknown(session: Session, repository: Repository) -> None:
    repository.user_idle("echo 'hypridle is not running' >&2; exit 3")
    assert problems(session, repository) == [("user-idle", "hypridle is not running")]


@pytest.mark.parametrize(
    "script", ["exit 0", "exit 1", "exit 2", "exit 127", "echo link: a; exit 1"]
)
def test_installer_that_fails_is_not_a_pass(
    session: Session, repository: Repository, script: str
) -> None:
    repository.install(script)
    area, problem = problems(session, repository)[-1]
    assert (area, problem.startswith("not checked: ")) == ("install", True)


def test_unknown_message_of_the_installer(session: Session, repository: Repository) -> None:
    repository.install("echo missing for shell: eza; echo something new")
    assert problems(session, repository) == [
        ("install", "missing for shell: eza"),
        ("install", "unknown message: something new"),
    ]


@pytest.mark.parametrize("status", [1, 2])
def test_user_idle_that_fails_is_not_a_pass(
    session: Session, repository: Repository, status: int
) -> None:
    repository.user_idle(f"exit {status}")
    assert problems(session, repository) == [
        ("user-idle", f"not checked: user-idle exited with {status}")
    ]


def test_every_problem_says_how_to_correct_it(session: Session, repository: Repository) -> None:
    session.answers["j/configerrors"] = ["b.lua:2: old"]
    session.answers["j/binds"] = [bind(8, "B"), bind(8, "B")]
    repository.install("echo missing for shell: eza; echo link: a")
    repository.user_idle("echo unknown; exit 3")
    found = diagnose(Hyprland(session.path), repository.root, lambda _: ["a.lua:1: wrong"])
    assert [item.fix for item in found] == [
        "Edit this file, then `hypr-axi reload`",
        "Run `hypr-axi reload`",
        "Remove one in hypr/config/keybindings.lua",
        "Install it",
        f"Run {repository.root}/install.sh",
        "Restart hypridle, then pause input once",
    ]


def test_one_failed_check_does_not_hide_the_others(
    session: Session, repository: Repository
) -> None:
    session.answers["j/binds"] = "unknown request"
    (repository.root / "install.sh").unlink()
    repository.user_idle("exit 2")
    assert [area for area, _ in problems(session, repository)] == ["binds", "install", "user-idle"]


def test_command_prints_problems(computer: Computer, session: Session) -> None:
    session.answers["j/binds"] = [bind(8, "B", "one"), bind(8, "B", "two")]
    result = computer.axi("doctor")
    assert (result.status, "ALT+B runs 2 bindings: one; two" in result.output) == (0, True)
    # The process behind the fake socket is Python, which cannot verify a config.
    assert 'config,"not checked: cannot verify' in result.output
