"""Run fake_server.lua inside a nvim of a test."""

import json
import subprocess
from pathlib import Path

from support.desktop import COMMAND, Desktop

SERVER = (Path(__file__).parent / "fake_server.lua").read_text()


def open_file(desktop: Desktop, text: str, options: str = "{}") -> int:
    """Start nvim on a.c with the fake server."""
    (desktop.files / "a.c").write_text(text)
    pid = desktop.nvim("a.c")
    start_server(desktop, pid, options)
    return pid


def start_server(desktop: Desktop, pid: int, options: str) -> None:
    desktop.lua(pid, f"return (function(...) {strip_comments(SERVER)} end)({options})")


def strip_comments(source: str) -> str:
    return "\n".join(line for line in source.splitlines() if not line.startswith("--"))


def received(desktop: Desktop, pid: int, method: str) -> list[int]:
    sent = json.loads(desktop.lua(pid, "return vim.json.encode(_G.received)"))
    return [item["version"] for item in sent if item["method"] == f"textDocument/{method}"]


def start_check(desktop: Desktop, pid: int, *arguments: str) -> subprocess.Popen[str]:
    """Return when the check waits for the servers."""
    check = subprocess.Popen(
        [str(COMMAND), "check", str(pid), *arguments],
        cwd=desktop.files,
        env=desktop.env,
        stdout=subprocess.PIPE,
        text=True,
    )
    desktop.wait_until(lambda: has_observer(desktop, pid) == "true")
    return check


def has_observer(desktop: Desktop, pid: int) -> str:
    return desktop.lua(
        pid,
        "return tostring(vim.lsp.get_clients()[1]"
        '.handlers["textDocument/publishDiagnostics"] ~= nil)',
    )
