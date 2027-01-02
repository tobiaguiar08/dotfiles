"""Run a command of tools/ as an agent does."""

import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

TOOLS = Path(__file__).parents[2] / "tools"


@dataclass(frozen=True)
class Result:
    status: int
    output: str


def run(tool: str, arguments: tuple[str, ...], directory: Path, env: Mapping[str, str]) -> Result:
    result = subprocess.run(
        [TOOLS / tool, *arguments],
        cwd=directory,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.stderr == ""
    return Result(result.returncode, result.stdout)
