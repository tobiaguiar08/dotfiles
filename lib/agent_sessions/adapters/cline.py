"""Cline: `cline history` lists the sessions and names the file with the messages."""

import json
import re
import shutil
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

from agent_sessions.adapters import query
from agent_sessions.session import AgentError, Session, Turn

# More than anyone has. Without it cline prints 50, also counting those left out here.
_LIMIT = 10_000

_ADDED = re.compile(r"<hook_context\b[^>]*>.*?</hook_context>", re.DOTALL)
_INPUT = re.compile(r"</?user_input\b[^>]*>")


class Cline:
    name = "cline"
    variables = ("CLINE_DIR", "CLINE_DATA_DIR")

    def installed(self) -> bool:
        return shutil.which("cline") is not None

    def sessions(self) -> list[Session]:
        command = ["cline", "history", "--json", "--limit", str(_LIMIT)]
        found = query.records(command, timeout=10)
        try:
            return [
                _session(item) for item in found if item["interactive"] and not item["isSubagent"]
            ]
        except (AttributeError, KeyError, TypeError, ValueError) as err:
            raise AgentError("`cline history` printed sessions in an unknown form") from err

    def running(self) -> frozenset[str]:
        # One background process holds all sessions, and any number of terminals
        # connect to it. Cline does not say which sessions are open.
        return frozenset()

    def turns(self, transcript: str) -> Iterator[Turn]:
        if not transcript:
            return
        try:
            messages = json.loads(Path(transcript).read_bytes())["messages"]
            for message in messages:
                if turn := _turn(message):
                    yield turn
        except OSError as err:
            raise AgentError(f"cannot read {transcript}: {err.strerror}") from err
        except (AttributeError, KeyError, TypeError, ValueError) as err:
            raise AgentError(f"{transcript} has an unknown form") from err

    def new(self) -> list[str]:
        return ["cline", "-i"]

    def resume(self, session_id: str) -> list[str]:
        return ["cline", "-i", "--id", session_id]


def _session(item: dict[str, Any]) -> Session:
    title = (item.get("metadata") or {}).get("title") or _typed(item.get("prompt") or "")
    transcript = item.get("messagesPath") or ""
    if not all(isinstance(x, str) for x in (item["sessionId"], title, item["cwd"], transcript)):
        raise TypeError
    return Session(
        agent=Cline.name,
        id=item["sessionId"],
        title=title,
        cwd=item["cwd"],
        updated=datetime.fromisoformat(item["updatedAt"]).astimezone(),
        transcript=transcript,
    )


def _turn(message: dict[str, Any]) -> Turn | None:
    role, content = message["role"], message["content"]
    if role not in ("user", "assistant"):
        return None
    if isinstance(content, str):
        text = content
    else:
        text = "\n".join(block["text"] for block in content if block["type"] == "text")
    if role == "user":
        text = _typed(text)
    return Turn(role, text.strip()) if text.strip() else None


def _typed(text: str) -> str:
    return _INPUT.sub("", _ADDED.sub("", text)).strip()
