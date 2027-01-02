"""Naming an instance by its tmux pane, window or pid."""

import pytest

from support.desktop import Desktop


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


def test_frozen_target_is_an_error(desktop: Desktop) -> None:
    pid = desktop.nvim("a.c")
    desktop.freeze(pid)
    result = desktop.axi("diagnostics", str(pid))
    assert (result.status, "no answer in 3 s" in result.output) == (1, True)


def test_pane_of_another_tmux_server_is_not_mixed_up(desktop: Desktop) -> None:
    desktop.nvim_in_tmux("work")
    other = desktop.nvim_in_tmux("hidden", "-L", "other")
    assert f'  "{other}",none,none,0,0,0,false\n' in desktop.axi("--fields", "nested").output


def test_failure_of_tmux_is_reported(desktop: Desktop, problems: int) -> None:
    programs = desktop.files / "bin"
    programs.mkdir()
    (programs / "tmux").write_text("#!/bin/sh\necho broken >&2\nexit 1\n")
    (programs / "tmux").chmod(0o755)
    result = desktop.axi("lsp", "work:0", PATH=f"{programs}:{desktop.env['PATH']}")
    assert "Not certain, tmux cannot list its panes" in result.output


def test_grouped_session_is_a_target_too(desktop: Desktop) -> None:
    desktop.nvim_in_tmux("my work")
    desktop.tmux("new-session", "-d", "-s", "second", "-t", "my work")
    assert desktop.axi("lsp", "second:0").status == 0
