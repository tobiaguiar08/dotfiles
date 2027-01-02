"""Coding agents that only exist in the home of a test."""

import json
import os
import shlex
from pathlib import Path
from typing import Any

Record = dict[str, Any]


def said(text: object, role: str = "user", at: str = "2026-03-02T10:00:00Z", **more: Any) -> Record:
    """A message in a Claude transcript."""
    record = {"type": role, "timestamp": at, "cwd": "/work", "entrypoint": "cli"}
    return {**record, "message": {"role": role, "content": text}, **more}


class Agents:
    def __init__(self, directory: Path) -> None:
        self.home = directory / "home"
        self.bin = directory / "bin"
        self.work = directory / "my work"
        for path in (self.home, self.bin, self.work):
            path.mkdir()
        self.env = {"HOME": str(self.home), "PATH": f"{self.bin}:{os.environ['PATH']}"}
        self._cline: list[Record] = []
        self.claude_runs()
        self.cline_lists()

    def program(self, name: str, script: str) -> None:
        path = self.bin / name
        path.write_text(f"#!/bin/sh\n{script}\n")
        path.chmod(0o755)

    def claude_runs(self, *ids: str) -> None:
        """Answer that these sessions are open. Any other call is recorded."""
        answer = shlex.quote(json.dumps([{"sessionId": name, "status": "idle"} for name in ids]))
        self.program("claude", f"[ \"$*\" != 'agents --json' ] || exec echo {answer}\n{_RECORD}")

    def claude(self, name: str, *records: Record | bytes) -> Path:
        path = self.home / ".claude/projects/-work" / f"{name}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [item if isinstance(item, bytes) else json.dumps(item).encode() for item in records]
        path.write_bytes(b"\n".join(lines) + b"\n")
        return path

    def cline(self, name: str, *messages: tuple[str, object], **more: Any) -> Path:
        path = self.home / f"{name}.messages.json"
        stored = [{"role": role, "content": content} for role, content in messages]
        path.write_text(json.dumps({"version": 1, "messages": stored}))
        self._cline.append(
            {
                "sessionId": name,
                "interactive": True,
                "isSubagent": False,
                "cwd": str(self.work),
                "prompt": '<user_input mode="act">the prompt</user_input>',
                "metadata": {"title": f"title of {name}"},
                "messagesPath": str(path),
                "updatedAt": "2026-03-03T10:00:00.000Z",
                **more,
            }
        )
        self.cline_lists()
        return path

    def cline_lists(self) -> None:
        answer = shlex.quote(json.dumps(self._cline))
        self.program("cline", f'[ "$1" != history ] || exec echo {answer}\n{_RECORD}')

    @property
    def started(self) -> Path:
        """Folder, command and storage variable of the agent that was started."""
        return self.home / "started"


_RECORD = """\
{ pwd; echo "${0##*/}" "$@"; echo "${CLAUDE_CONFIG_DIR-unset}"; } > "$HOME/started.part"
mv "$HOME/started.part" "$HOME/started\""""
