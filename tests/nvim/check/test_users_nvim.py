"""A check leaves the work and the lists of the user as they were."""

import time

import pytest

from support.desktop import Desktop
from support.fake_server import open_file, received, start_check


def test_unsaved_changes_are_kept(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n")
    desktop.lua(pid, 'vim.api.nvim_buf_set_lines(0, 0, -1, true, {"mine"})')
    (desktop.files / "a.c").write_text("other\n")
    result = desktop.axi("check", str(pid))
    kept = desktop.lua(pid, "return vim.api.nvim_buf_get_lines(0, 0, -1, true)[1]")
    assert (result.status, kept, "unsaved changes in nvim" in result.output) == (1, "mine", True)


def test_file_in_insert_mode_is_left_alone(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n")
    desktop.lua(pid, 'vim.api.nvim_input("i")')
    time.sleep(0.1)
    assert "not in normal mode" in desktop.axi("check", str(pid)).output


def test_without_autoread_nvim_is_not_asked(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n")
    desktop.lua(pid, "vim.o.autoread = false")
    (desktop.files / "a.c").write_text("ERR bad\n")
    assert "the option autoread is off" in desktop.axi("check", str(pid)).output


def test_deleted_file_is_unconfirmed(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n")
    (desktop.files / "a.c").unlink()
    assert "not on disk" in desktop.axi("check", str(pid)).output


def test_next_edit_has_a_higher_version(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n")
    desktop.axi("check", str(pid))
    desktop.axi("check", str(pid))
    desktop.lua(pid, 'vim.api.nvim_buf_set_lines(0, 0, 0, true, {"new"})')
    time.sleep(0.5)
    assert received(desktop, pid, "didChange")[0] > received(desktop, pid, "didOpen")[-1]


@pytest.mark.parametrize("options", ["{ delay = 300 }", "{ delay = 300, pull = true }"])
def test_list_is_filled_again_after_a_repeated_check(desktop: Desktop, options: str) -> None:
    pid = open_file(desktop, "ERR bad\n", options)
    desktop.axi("check", str(pid))
    desktop.axi("check", str(pid))
    assert "1 of 1 diagnostics" in desktop.axi("diagnostics").output


def test_versions_are_never_used_twice(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n")
    desktop.axi("check", str(pid))
    desktop.axi("check", str(pid))
    desktop.axi("check", str(pid))
    tick = int(desktop.lua(pid, "return vim.b.changedtick"))
    used = [version for version in received(desktop, pid, "didOpen") if version > tick]
    assert len(used) == len(set(used)) >= 2


def test_closing_a_file_meanwhile_shows_no_error(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n", "{ delay = 500 }")
    check = start_check(desktop, pid, "--timeout", "2")
    desktop.lua(pid, 'vim.cmd("bwipeout")')
    check.communicate()
    assert desktop.lua(pid, "return vim.v.errmsg .. vim.fn.execute('messages')").strip() == ""


def test_failing_autocommand_does_not_stop_the_check(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n")
    desktop.lua(
        pid,
        'vim.api.nvim_create_autocmd("FileChangedShellPost",'
        ' { callback = function() error("mine") end })',
    )
    (desktop.files / "a.c").write_text("changed\n")
    output = desktop.axi("check", str(pid), "--timeout", "3").output
    assert output.startswith("error: ") and "did not start" not in output


def test_refreshes_do_not_multiply_the_requests(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n", "{ pull = true, delay = 400 }")
    check = start_check(desktop, pid, "--timeout", "3")
    desktop.lua(
        pid,
        "for number = 1, 20 do vim.defer_fn(function()"
        " vim.lsp.diagnostic._refresh(1) end, number * 50) end",
    )
    check.communicate()
    # One of nvim and one of the check for each refresh, and a few at the start.
    assert int(desktop.lua(pid, "return _G.pulls")) < 50
