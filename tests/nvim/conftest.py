import pytest

from support.desktop import Desktop

PROBLEMS = """
vim.diagnostic.set(vim.api.nvim_create_namespace("test"), 0, {
  { lnum = 4, col = 2, severity = 2, message = "unused, really", source = "lint", code = 7 },
  { lnum = 0, col = 0, severity = 1, message = "no such type" },
  { lnum = 1, col = 0, severity = 4, message = "rename it" },
})
"""


@pytest.fixture
def problems(desktop: Desktop) -> int:
    (desktop.files / "a.c").write_text("x\n" * 9)
    pid = desktop.nvim("a.c")
    desktop.lua(pid, PROBLEMS)
    return pid
