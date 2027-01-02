"""Listing the problems, and what an empty list does not say."""

import os
import subprocess

import pytest

from support.desktop import COMMAND, Desktop


def test_diagnostics_lists_errors_first_and_hides_hints(desktop: Desktop, problems: int) -> None:
    assert desktop.axi("diagnostics").output == (
        "count: 2 of 3 diagnostics\n"
        "open_files: 1\n"
        'total: "1 error, 1 warn, 0 info, 1 hint"\n'
        "diagnostics[2]{target,location,severity,message}:\n"
        f'  "{problems}","a.c:1:1",error,no such type\n'
        f'  "{problems}","a.c:5:3",warn,"unused, really"\n'
        "no_language_server[1]: a.c\n"
        "help[1]: Add `--severity hint` to see every severity\n"
    )


def test_limit_says_how_many_there_are(desktop: Desktop, problems: int) -> None:
    assert "Add `--limit 2` to see all of them" in desktop.axi("diagnostics", "--limit", "1").output


def test_long_message_is_shortened(desktop: Desktop) -> None:
    pid = desktop.nvim("a.c")
    desktop.lua(
        pid,
        'vim.diagnostic.set(1, 0, {{ lnum = 0, col = 0, message = ("x"):rep(600) }})',
    )
    assert "(truncated, 600 chars total)" in desktop.axi("diagnostics").output


def test_unsaved_file_is_named(desktop: Desktop, problems: int) -> None:
    desktop.lua(problems, 'vim.api.nvim_buf_set_lines(0, 0, 0, true, {"new"})')
    assert "unsaved_in_nvim[1]: a.c" in desktop.axi("diagnostics").output


def test_file_that_is_not_open_is_an_error(desktop: Desktop, problems: int) -> None:
    result = desktop.axi("diagnostics", "--file", "other.c")
    assert (result.status, result.output.splitlines()[0]) == (
        1,
        'error: "other.c is not open in nvim, so its problems are unknown"',
    )


def test_file_selects_its_problems(desktop: Desktop, problems: int) -> None:
    desktop.lua(problems, 'vim.cmd.edit("b.c")')
    output = desktop.axi("diagnostics", "--file", "b.c").output
    assert output.startswith("count: 0 of 0 diagnostics\nopen_files: 1\n")


def test_frozen_instance_does_not_hide_the_others(desktop: Desktop, problems: int) -> None:
    frozen = desktop.nvim_in_tmux("work")
    desktop.freeze(frozen)
    output = desktop.axi("diagnostics").output
    assert "2 of 3 diagnostics" in output
    assert 'unreadable[1]{target,reason}:\n  "work:0.0",' in output


def test_empty_list_says_that_it_proves_nothing(desktop: Desktop) -> None:
    desktop.nvim("a.c")
    assert "note: " in desktop.axi("diagnostics").output


def test_edit_on_disk_of_the_same_size_is_named(desktop: Desktop, problems: int) -> None:
    (desktop.files / "a.c").write_text("y\n" * 9)
    assert "changed_on_disk_not_reloaded[1]: a.c" in desktop.axi("diagnostics").output


def test_blank_file_filled_on_disk_is_named(desktop: Desktop) -> None:
    (desktop.files / "a.c").touch()
    desktop.nvim("a.c")
    (desktop.files / "a.c").write_text("int x;\n")
    assert "changed_on_disk_not_reloaded[1]: a.c" in desktop.axi("diagnostics").output


@pytest.mark.parametrize(
    "content", [b"a\nb\n", b"a\r\nb\r\n", b"no newline", b"", b"\n", b"\xc3\xa9\n"]
)
def test_unchanged_file_is_not_named_as_changed(desktop: Desktop, content: bytes) -> None:
    (desktop.files / "a.c").write_bytes(content)
    desktop.nvim("a.c")
    assert "changed_on_disk" not in desktop.axi("diagnostics").output


def test_file_may_be_open_where_nobody_answers(desktop: Desktop) -> None:
    desktop.freeze(desktop.nvim("a.c"))
    assert "Not certain" in desktop.axi("diagnostics", "--file", "a.c").output


def test_problem_without_message_is_listed(desktop: Desktop) -> None:
    pid = desktop.nvim("a.c")
    desktop.lua(pid, "vim.diagnostic.set(1, 0, {{ lnum = 0, col = 0, code = {} }})")
    assert "count: 1 of 1 diagnostics\n" in desktop.axi("diagnostics").output


def test_file_name_that_is_not_utf8(desktop: Desktop) -> None:
    name = os.fsdecode(b"caf\xe9.c")
    desktop.nvim(name)
    assert desktop.axi("diagnostics", "--file", name).status == 0


def test_deleted_directory_still_works(desktop: Desktop, problems: int) -> None:
    command = f"mkdir gone && cd gone && rmdir ../gone && {COMMAND} diagnostics"
    result = subprocess.run(
        ["sh", "-c", command],
        cwd=desktop.files,
        env=desktop.env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert (result.returncode, result.stderr) == (0, "")


def test_full_shows_long_messages(desktop: Desktop) -> None:
    pid = desktop.nvim("a.c")
    desktop.lua(pid, 'vim.diagnostic.set(1, 0, {{ lnum = 0, col = 0, message = ("x"):rep(600) }})')
    assert "x" * 600 in desktop.axi("diagnostics", "--full").output


def test_severity_error_hides_warnings(desktop: Desktop, problems: int) -> None:
    assert "count: 1 of 3 diagnostics\n" in desktop.axi("diagnostics", "--severity", "error").output
