"""install.sh, on a copy of the repository and an empty home."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).parents[2]


class Machine:
    def __init__(self, directory: Path) -> None:
        self.home = directory / "home"
        self.home.mkdir()
        # install.sh also links the settings of the machine, inside the repository.
        self.repository = directory / "dotfiles"
        ignored = shutil.ignore_patterns(".git", ".local", "__pycache__", ".*_cache", "machine.*")
        shutil.copytree(REPOSITORY, self.repository, symlinks=True, ignore=ignored)

    def install(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [self.repository / "install.sh", *arguments],
            env={**os.environ, "HOME": str(self.home)},
            capture_output=True,
            text=True,
            check=False,
        )


@pytest.fixture
def machine(tmp_path: Path) -> Machine:
    return Machine(tmp_path)


def test_every_tool_is_linked(machine: Machine) -> None:
    machine.install()
    linked = {path.name: path.resolve() for path in (machine.home / ".local/bin").iterdir()}
    assert linked == {path.name: path for path in machine.repository.glob("tools/*/*")}


def test_second_run_changes_nothing(machine: Machine) -> None:
    machine.install()
    assert "links unchanged\n" in machine.install().stdout


def test_dry_run_creates_nothing(machine: Machine) -> None:
    machine.install("--dry-run")
    assert list(machine.home.iterdir()) == []


def test_existing_file_is_kept(machine: Machine) -> None:
    (machine.home / ".zshrc").write_text("mine")
    result = machine.install()
    assert (result.returncode, (machine.home / ".zshrc").read_text()) == (1, "mine")


def test_conflict_does_not_stop_the_other_links(machine: Machine) -> None:
    (machine.home / ".zshrc").write_text("mine")
    machine.install()
    assert (machine.home / ".tmux.conf").is_symlink()


def test_unknown_flag_is_refused(machine: Machine) -> None:
    assert machine.install("--force").returncode == 2
