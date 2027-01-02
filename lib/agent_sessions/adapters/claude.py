"""Claude Code: one file per session, <config>/projects/<folder>/<id>.jsonl.

The format is internal to Claude Code, so unknown records are ignored. Files can
hold damaged lines, also bytes that are not text, after a crash.
"""

import json
import os
import re
import shutil
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

from agent_sessions.adapters import query
from agent_sessions.session import AgentError, Session, Turn

_Record = dict[str, Any]

# Written by the program into what the user said.
_ADDED = re.compile(
    r"<(system-reminder|local-command-[a-z]+|bash-stdout|bash-stderr|task-notification"
    r"|command-message)\b[^>]*>.*?</\1>",
    re.DOTALL,
)
_PASTED = re.compile(r"</?pasted_content\b[^>]*>")
_COMMAND = re.compile(r"<command-name>(.*?)</command-name>", re.DOTALL)
_ARGUMENTS = re.compile(r"<command-args>(.*?)</command-args>", re.DOTALL)
_SHELL = re.compile(r"<bash-input>(.*?)</bash-input>", re.DOTALL)


class Claude:
    name = "claude"
    variables = ("CLAUDE_CONFIG_DIR",)

    def installed(self) -> bool:
        return shutil.which("claude") is not None

    def sessions(self) -> list[Session]:
        config = os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude"
        found = []
        for path in Path(config, "projects").glob("*/*.jsonl"):
            try:
                session = _session(path)
            except FileNotFoundError:
                continue  # deleted meanwhile
            except OSError as err:
                raise AgentError(f"cannot read {path}: {err.strerror}") from err
            if session:
                found.append(session)
        return found

    def running(self) -> frozenset[str]:
        active = query.records(["claude", "agents", "--json"], timeout=5)
        return frozenset(str(item.get("sessionId")) for item in active)

    def turns(self, transcript: str) -> Iterator[Turn]:
        try:
            for record in _records(Path(transcript)):
                if turn := _turn(record):
                    yield turn
        except OSError as err:
            raise AgentError(f"cannot read {transcript}: {err.strerror}") from err

    def new(self) -> list[str]:
        return ["claude"]

    def resume(self, session_id: str) -> list[str]:
        return ["claude", "--resume", session_id]


def _records(path: Path) -> Iterator[_Record]:
    with path.open("rb") as lines:
        for line in lines:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if isinstance(record, dict):
                yield record


def _session(path: Path) -> Session | None:
    """None if a person cannot continue it: started by a program, or without a message."""
    cwd = entrypoint = custom_title = own_title = prompt = ""
    updated = None
    for record in _records(path):
        # The folder can change during a session. Claude files it under the first.
        cwd = cwd or str(record.get("cwd") or "")
        entrypoint = entrypoint or str(record.get("entrypoint") or "")
        match record.get("type"):
            case "custom-title":
                custom_title = str(record.get("customTitle") or "")
            case "ai-title":
                own_title = str(record.get("aiTitle") or "")
            case "user" | "assistant":
                # Not the time of the file, which also changes without a message.
                updated = _time(record) or updated
                if not prompt and (turn := _turn(record)) and turn.role == "user":
                    prompt = turn.text
    if updated is None or not cwd or entrypoint.startswith("sdk"):
        return None
    title = custom_title or own_title or prompt
    return Session(Claude.name, path.stem, title, cwd, updated, str(path))


def _time(record: _Record) -> datetime | None:
    try:
        return datetime.fromisoformat(record["timestamp"]).astimezone()
    except (KeyError, TypeError, ValueError):
        return None


def _turn(record: _Record) -> Turn | None:
    role = record.get("type")
    if role not in ("user", "assistant"):
        return None
    if any(record.get(flag) for flag in ("isMeta", "isSidechain", "isCompactSummary")):
        return None
    origin = record.get("origin")
    if isinstance(origin, dict) and origin.get("kind") != "human":
        return None
    message = record.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    text = _text(content)
    if role == "user":
        text = _typed(text)
    return Turn(role, text.strip()) if text.strip() else None


def _text(content: object) -> str:
    if isinstance(content, str):
        return content
    blocks = content if isinstance(content, list) else []
    return "\n".join(
        str(block.get("text") or "")
        for block in blocks
        if isinstance(block, dict) and block.get("type") == "text"
    )


def _typed(text: str) -> str:
    """What the user typed, without what the program added."""
    text = _PASTED.sub("", _ADDED.sub("", text))
    if command := _COMMAND.search(text):
        arguments = _ARGUMENTS.search(text)
        return f"/{command[1].strip().lstrip('/')} {arguments[1] if arguments else ''}"
    return _SHELL.sub(r"! \1", text)
