"""Which answers of a server count as results for the new text."""

import time

import pytest

from support.desktop import Desktop
from support.fake_server import open_file, start_check, start_server


def test_new_error_on_disk_is_found(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n")
    (desktop.files / "a.c").write_text("fine\nERR bad\n")
    result = desktop.axi("check", str(pid))
    assert (result.status, result.output) == (
        0,
        "confirmed: 1\n"
        "unconfirmed: []\n"
        "count: 1 of 1 diagnostics\n"
        "open_files: 1\n"
        'total: "1 error, 0 warn, 0 info, 0 hint"\n'
        "diagnostics[1]{target,location,severity,message}:\n"
        f'  "{pid}","a.c:2:1",error,ERR bad\n',
    )


def test_fixed_error_is_gone(desktop: Desktop) -> None:
    pid = open_file(desktop, "ERR bad\n")
    (desktop.files / "a.c").write_text("fine\n")
    result = desktop.axi("check", str(pid))
    assert (result.status, "0 of 0 diagnostics" in result.output) == (0, True)


def test_empty_list_from_the_close_is_not_the_answer(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n", "{ delay = 1000 }")
    (desktop.files / "a.c").write_text("ERR bad\n")
    assert "1 of 1 diagnostics" in desktop.axi("check", str(pid)).output


def test_late_result_for_older_text_is_not_the_answer(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n", "{ late_empty = true, delay = 300 }")
    (desktop.files / "a.c").write_text("ERR bad\n")
    assert "1 of 1 diagnostics" in desktop.axi("check", str(pid)).output


def test_unchanged_file_is_confirmed(desktop: Desktop) -> None:
    pid = open_file(desktop, "ERR bad\n")
    result = desktop.axi("check", str(pid))
    assert (result.status, "1 of 1 diagnostics" in result.output) == (0, True)


def test_server_that_pulls_is_confirmed(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n", "{ pull = true }")
    (desktop.files / "a.c").write_text("ERR bad\n")
    result = desktop.axi("check", str(pid))
    assert (result.status, "1 of 1 diagnostics" in result.output) == (0, True)


def test_cancelled_request_is_not_the_answer(desktop: Desktop) -> None:
    pid = open_file(desktop, "ERR bad\n", "{ pull = true, delay = 100 }")
    refresh = "vim.defer_fn(function() vim.lsp.diagnostic._refresh(1) end, {})"
    desktop.lua(pid, " ".join(refresh.format(500 + 50 * number) for number in range(10)))
    result = desktop.axi("check", str(pid))
    later = desktop.axi("diagnostics").output
    assert (result.status, "1 of 1 diag" in result.output, "1 of 1 diag" in later) == (
        0,
        True,
        True,
    )


@pytest.mark.parametrize(
    ("options", "reason"),
    [
        ("{ silent = true }", "no result in time"),
        ("{ unversioned = true }", "the server does not say which text its results are for"),
    ],
)
def test_server_without_proof_is_unconfirmed(desktop: Desktop, options: str, reason: str) -> None:
    pid = open_file(desktop, "fine\n", options)
    result = desktop.axi("check", str(pid), "--timeout", "1")
    assert (result.status, f"  a.c,fake,{reason}\n" in result.output) == (1, True)


def test_every_server_must_confirm(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n")
    start_server(desktop, pid, '{ name = "mute", silent = true }')
    result = desktop.axi("check", str(pid), "--timeout", "1")
    assert (result.status, "confirmed: 1\nunconfirmed[1]" in result.output) == (1, True)


def test_file_without_server_confirms_nothing(desktop: Desktop) -> None:
    (desktop.files / "b.txt").write_text("x\n")
    pid = desktop.nvim("b.txt")
    result = desktop.axi("check", str(pid))
    assert (result.status, "no_language_server[1]: b.txt" in result.output) == (1, True)


def test_old_list_with_the_new_version_is_not_the_answer(desktop: Desktop) -> None:
    pid = open_file(desktop, "ERR one\n", "{ stale_first = true }")
    (desktop.files / "a.c").write_text("ERR one\nERR two\n")
    assert "2 of 2 diagnostics" in desktop.axi("check", str(pid)).output


def test_stale_list_after_the_right_one_withdraws_it(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n", "{ stale_last = true }")
    start_server(desktop, pid, '{ name = "slow", delay = 800 }')
    (desktop.files / "a.c").write_text("ERR bad\n")
    assert desktop.axi("check", str(pid), "--timeout", "2").status == 1


def test_list_emptied_by_a_cancelled_request_is_asked_again(desktop: Desktop) -> None:
    pid = open_file(desktop, "ERR bad\n", "{ pull = true, delay = 100 }")
    start_server(desktop, pid, '{ name = "slow", delay = 1500 }')
    check = start_check(desktop, pid)
    time.sleep(0.5)
    refresh = "vim.lsp.diagnostic._refresh(1)"
    desktop.lua(pid, f"{refresh} vim.defer_fn(function() {refresh} end, 30)")
    assert "2 of 2 diagnostics" in check.communicate()[0]


def test_server_that_is_starting_is_unconfirmed(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n")
    start_server(desktop, pid, '{ name = "late", starting = true }')
    result = desktop.axi("check", str(pid))
    assert (result.status, "a.c,late,still starting" in result.output) == (1, True)


def test_server_registered_for_another_language_than_the_current(desktop: Desktop) -> None:
    (desktop.files / "b.py").write_text("ERR bad\n")
    pid = desktop.nvim("b.py")
    start_server(desktop, pid, '{ name = "python", pull = true, registers = "python" }')
    time.sleep(0.2)
    (desktop.files / "a.c").write_text("fine\n")
    desktop.lua(pid, 'vim.cmd.edit("a.c")')
    start_server(desktop, pid, "{}")
    result = desktop.axi("check", str(pid))
    assert (result.status, "1 of 1 diagnostics" in result.output) == (0, True)


@pytest.mark.parametrize(
    "change",
    [
        'vim.api.nvim_buf_set_lines(0, 0, -1, true, {"ERR"}) vim.cmd("silent write")',
        'vim.cmd("bwipeout")',
    ],
)
def test_file_changed_or_closed_meanwhile_is_unconfirmed(desktop: Desktop, change: str) -> None:
    pid = open_file(desktop, "fine\n", "{ delay = 1000 }")
    check = start_check(desktop, pid, "--timeout", "3")
    desktop.lua(pid, change)
    output = check.communicate()[0]
    assert (check.returncode, "changed or closed in nvim meanwhile" in output) == (1, True)


def test_unreadable_result_is_not_replaced_by_the_old_one(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n", "{ delay = 500 }")
    check = start_check(desktop, pid, "--timeout", "2")
    desktop.lua(pid, 'vim.diagnostic.get = function() error("broken") end')
    assert "nvim could not read the results" in check.communicate()[0]


def test_result_is_taken_before_the_lists_are_emptied(desktop: Desktop) -> None:
    # Only a repeated check restores the version, and here it ends before the
    # server has filled the list again.
    pid = open_file(desktop, "ERR bad\n", "{ delay = 1000 }")
    desktop.axi("check", str(pid))
    assert "1 of 1 diagnostics" in desktop.axi("check", str(pid), "--timeout", "2").output


def test_server_that_stops_after_its_result_withdraws_it(desktop: Desktop) -> None:
    pid = open_file(desktop, "ERR bad\n")
    start_server(desktop, pid, '{ name = "slow", delay = 1500 }')
    check = start_check(desktop, pid)
    time.sleep(0.6)
    desktop.lua(pid, 'vim.lsp.get_clients({ name = "fake" })[1]:stop(true)')
    output = check.communicate()[0]
    assert (check.returncode, "a.c,fake,the server stopped meanwhile" in output) == (1, True)


def test_server_that_starts_meanwhile_is_unconfirmed(desktop: Desktop) -> None:
    pid = open_file(desktop, "fine\n", "{ delay = 800 }")
    check = start_check(desktop, pid)
    start_server(desktop, pid, '{ name = "new" }')
    output = check.communicate()[0]
    assert (check.returncode, "a.c,new,the server started meanwhile" in output) == (1, True)
