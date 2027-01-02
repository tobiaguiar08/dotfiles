import os
import subprocess

import pytest
from desktop import COMMAND, START_CLIENT, Desktop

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


def test_no_instance_is_a_definite_answer(desktop: Desktop) -> None:
    assert "count: 0 nvim instances running\ninstances: []\n" in desktop.axi().output


def test_home_names_the_command_first(desktop: Desktop) -> None:
    assert desktop.axi().output.startswith("bin: ")


def test_home_counts_problems(desktop: Desktop, problems: int) -> None:
    assert f'  "{problems}",a.c,none,1,1,1\n' in desktop.axi().output


def test_home_adds_fields(desktop: Desktop, problems: int) -> None:
    assert (
        "{target,current_file,clients,open_files,errors,warnings,pane,pid}"
        in desktop.axi("--fields", "pane,pid").output
    )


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


def test_lsp_shows_client_and_root(desktop: Desktop) -> None:
    pid = desktop.nvim("a.c")
    desktop.lua(pid, START_CLIENT)
    assert desktop.axi("lsp").output == (
        "count: 1 of 1 open files have a language server\n"
        "files[1]{target,file,filetype,clients}:\n"
        f'  "{pid}",a.c,c,fake\n'
        "clients[1]{target,client,root}:\n"
        f'  "{pid}",fake,/work\n'
    )


@pytest.mark.parametrize("target", ["work:0", "work:0.0", "%0"])
def test_target_names_a_tmux_pane(desktop: Desktop, target: str) -> None:
    desktop.nvim_in_tmux("work")
    assert desktop.axi("lsp", target).status == 0


def test_instance_in_a_pane_is_not_nested(desktop: Desktop) -> None:
    pid = desktop.nvim_in_tmux("work")
    output = desktop.axi("--fields", "pane,pid,nested").output
    assert f'  "work:0.0",none,none,0,0,0,%0,{pid},false\n' in output


def test_target_without_nvim_lists_the_others(desktop: Desktop) -> None:
    desktop.nvim_in_tmux("work")
    result = desktop.axi("lsp", "work:3")
    assert (result.status, result.output) == (
        1,
        'error: "no nvim runs in work:3"\nhelp[1]: "nvim runs in: work:0.0"\n',
    )


def test_instance_in_a_terminal_of_nvim_is_nested(desktop: Desktop) -> None:
    outer = desktop.nvim_in_tmux("work")
    desktop.lua(outer, 'vim.cmd("terminal env -u NVIM nvim --clean")')
    desktop.wait_for_instances(2)
    output = desktop.axi("--fields", "nested").output
    assert '  "work:0.0",none,none,0,0,0,true\n' in output


def test_frozen_instance_does_not_hide_the_others(desktop: Desktop, problems: int) -> None:
    frozen = desktop.nvim_in_tmux("work")
    desktop.freeze(frozen)
    output = desktop.axi("diagnostics").output
    assert "2 of 3 diagnostics" in output
    assert 'unreadable[1]{target,reason}:\n  "work:0.0",' in output


def test_frozen_target_is_an_error(desktop: Desktop) -> None:
    pid = desktop.nvim("a.c")
    desktop.freeze(pid)
    result = desktop.axi("diagnostics", str(pid))
    assert (result.status, "no answer in 3 s" in result.output) == (1, True)


def test_socket_of_a_dead_instance_is_counted(desktop: Desktop, problems: int) -> None:
    desktop.kill(problems)
    assert "instances: []\nstale_sockets: 1\n" in desktop.axi().output


@pytest.mark.parametrize(
    "arguments",
    [
        ("--stat",),
        ("bogus",),
        ("lsp", "--severity", "warn"),
        ("lsp", "work"),
        ("diagnostics", "--sev", "warn"),
        ("diagnostics", "--severity", "bad"),
        ("diagnostics", "--limit", "0"),
        ("--fields", "nope"),
        ("--fields", "pid", "lsp"),
        ("diagnostics", "--file", ""),
    ],
)
def test_wrong_usage(desktop: Desktop, arguments: tuple[str, ...]) -> None:
    result = desktop.axi(*arguments)
    assert (result.status, result.output.startswith("error: ")) == (2, True)


def test_unknown_flag_lists_those_of_the_subcommand(desktop: Desktop) -> None:
    output = desktop.axi("lsp", "--stat", "closed").output
    assert (
        output
        == 'error: unknown argument --stat\nhelp[1]: "valid flags for `nvim-axi lsp`: --help"\n'
    )


@pytest.mark.parametrize("flag", ["-v", "-V", "--version"])
def test_version_is_bare(desktop: Desktop, flag: str) -> None:
    assert desktop.axi(flag).output == "0.1.0\n"


def test_home_shows_the_clients_of_the_current_file_only(desktop: Desktop) -> None:
    pid = desktop.nvim("a.c")
    desktop.lua(pid, START_CLIENT)
    desktop.lua(pid, 'vim.cmd.edit("b.txt")')
    assert f'  "{pid}",b.txt,none,2,0,0\n' in desktop.axi().output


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


def test_pane_of_another_tmux_server_is_not_mixed_up(desktop: Desktop) -> None:
    desktop.nvim_in_tmux("work")
    other = desktop.nvim_in_tmux("hidden", "-L", "other")
    assert f'  "{other}",none,none,0,0,0,false\n' in desktop.axi("--fields", "nested").output


def test_second_socket_is_the_same_instance(desktop: Desktop, problems: int) -> None:
    desktop.lua(problems, f'vim.fn.serverstart("{desktop.runtime}/nvim.{problems}.1")')
    assert "count: 1 nvim instances running\n" in desktop.axi().output


def test_home_counts_who_answered(desktop: Desktop) -> None:
    desktop.freeze(desktop.nvim("a.c"))
    assert "count: 0 of 1 running nvim instances answered\n" in desktop.axi().output


def test_file_may_be_open_where_nobody_answers(desktop: Desktop) -> None:
    desktop.freeze(desktop.nvim("a.c"))
    assert "Not certain" in desktop.axi("diagnostics", "--file", "a.c").output


def test_failure_of_tmux_is_reported(desktop: Desktop, problems: int) -> None:
    programs = desktop.files / "bin"
    programs.mkdir()
    (programs / "tmux").write_text("#!/bin/sh\necho broken >&2\nexit 1\n")
    (programs / "tmux").chmod(0o755)
    result = desktop.axi("lsp", "work:0", PATH=f"{programs}:{desktop.env['PATH']}")
    assert "Not certain, tmux cannot list its panes" in result.output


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


def test_grouped_session_is_a_target_too(desktop: Desktop) -> None:
    desktop.nvim_in_tmux("my work")
    desktop.tmux("new-session", "-d", "-s", "second", "-t", "my work")
    assert desktop.axi("lsp", "second:0").status == 0
