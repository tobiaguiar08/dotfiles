"""Which instance and files a check covers."""

from support.desktop import Desktop
from support.fake_server import open_file


def test_target_with_several_instances_is_refused(desktop: Desktop) -> None:
    desktop.nvim_in_tmux("work")
    desktop.tmux("split-window", "-t", "work", "-c", str(desktop.files), "nvim --clean")
    desktop.wait_for_instances(2)
    result = desktop.axi("check", "work:0")
    assert (result.status, "Choose one of: " in result.output) == (2, True)


def test_target_is_required(desktop: Desktop) -> None:
    assert desktop.axi("check").status == 2


def test_only_the_named_file_is_checked(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n")
    desktop.lua(pid, 'vim.cmd.edit("b.txt")')
    assert desktop.axi("check", str(pid), "--file", "a.c").status == 0
