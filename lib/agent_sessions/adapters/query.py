"""Ask the command of an agent for JSON."""

import json
import subprocess
from collections.abc import Sequence
from typing import Any

from agent_sessions.session import AgentError


def records(command: Sequence[str], timeout: float) -> list[dict[str, Any]]:
    shown = " ".join(command[:2])
    try:
        result = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as err:
        raise AgentError(f"`{shown}` did not answer within {timeout:g} s") from err
    except OSError as err:
        raise AgentError(f"`{shown}` does not start: {err.strerror}") from err
    if result.returncode != 0:
        raise AgentError(f"`{shown}` failed with exit status {result.returncode}")
    try:
        answer = json.loads(result.stdout)
    except ValueError as err:
        raise AgentError(f"`{shown}` did not print JSON") from err
    if not isinstance(answer, list) or not all(isinstance(item, dict) for item in answer):
        raise AgentError(f"`{shown}` did not print a list of objects")
    return answer
