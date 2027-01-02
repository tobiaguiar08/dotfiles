"""The view without a command."""

from support.desktop import START_CLIENT, Desktop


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


def test_socket_of_a_dead_instance_is_counted(desktop: Desktop, problems: int) -> None:
    desktop.kill(problems)
    assert "instances: []\nstale_sockets: 1\n" in desktop.axi().output


def test_home_shows_the_clients_of_the_current_file_only(desktop: Desktop) -> None:
    pid = desktop.nvim("a.c")
    desktop.lua(pid, START_CLIENT)
    desktop.lua(pid, 'vim.cmd.edit("b.txt")')
    assert f'  "{pid}",b.txt,none,2,0,0\n' in desktop.axi().output


def test_second_socket_is_the_same_instance(desktop: Desktop, problems: int) -> None:
    desktop.lua(problems, f'vim.fn.serverstart("{desktop.runtime}/nvim.{problems}.1")')
    assert "count: 1 nvim instances running\n" in desktop.axi().output


def test_home_counts_who_answered(desktop: Desktop) -> None:
    desktop.freeze(desktop.nvim("a.c"))
    assert "count: 0 of 1 running nvim instances answered\n" in desktop.axi().output
