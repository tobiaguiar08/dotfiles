"""What the list offers."""

import os
from pathlib import Path

import pytest

from support.terminal import Terminal
from support.tmux import COMMAND, Tmux, tty
from tmux_windows import servers

# A whole row of another window, as the tool asks for it.
FORGED = "x\n$0\t@0\t7\t9999999999\tfake\tfake\tsh\t/end"


def test_windows_of_every_server(tmux: Tmux) -> None:
    tmux.start("here", "work", "-c", str(tmux.home))
    tmux.start("there", "far", "-c", str(tmux.home))
    tmux.find()
    assert sorted(row.split() for row in tmux.rows) == [
        ["here", "work:0", "main", "sh", "~"],
        ["there", "far:0", "main", "sh", "~"],
    ]


def test_name_of_the_only_server_is_not_shown(tmux: Tmux) -> None:
    tmux.start("here", "work", "-c", str(tmux.home))
    tmux.find()
    assert [row.split() for row in tmux.rows] == [["work:0", "main", "sh", "~"]]


def test_server_that_ended_is_left_out_silently(tmux: Tmux) -> None:
    tmux.start("here", "work")
    tmux.start("there", "far")
    tmux.crash("there")
    tmux.find()
    assert (len(tmux.rows), "Left out" in tmux.arguments) == (1, False)


def test_server_that_hangs_is_named(tmux: Tmux) -> None:
    tmux.start("here", "work")
    tmux.start("there", "far")
    tmux.freeze("there")
    tmux.find()
    assert len(tmux.rows) == 1
    assert f"Left out: tmux on {tmux.sockets}/there does not answer" in tmux.arguments


def test_this_server_comes_first(tmux: Tmux, terminal: Terminal) -> None:
    tmux.run("there", "rename-window", "-t", "far", "later")
    tmux.find(tty(terminal))
    assert ["work:0" in row for row in tmux.rows] == [True, False]


def test_last_active_window_comes_first(tmux: Tmux) -> None:
    tmux.start("here", "old")
    tmux.start("there", "new")
    tmux.run("there", "new-window", "-d", "-t", "new:5", "while sleep 0.1; do echo; done")
    # tmux counts in seconds, and the shells can still print their prompt.
    tmux.wait(
        lambda: (
            active(tmux, "there", "new:5")
            > max(active(tmux, "here", "old:0"), active(tmux, "there", "new:0"))
        ),
        "no later activity",
    )
    tmux.find()
    assert "new:5" in tmux.rows[0]


def active(tmux: Tmux, server: str, window: str) -> int:
    return int(tmux.show(server, window, "#{window_activity}"))


def test_current_window_is_marked(tmux: Tmux, terminal: Terminal) -> None:
    tmux.run("here", "new-window", "-d", "-t", "work:4", "sh")
    tmux.find(tty(terminal))
    assert ["work:0" in row for row in tmux.rows if "●" in row] == [True]


def test_every_session_of_a_group_has_its_row(tmux: Tmux) -> None:
    tmux.start("here", "work")
    tmux.run("here", "new-session", "-d", "-s", "second", "-t", "work")
    tmux.find()
    assert sorted(row.split()[0] for row in tmux.rows) == ["second:0", "work:0"]


@pytest.mark.parametrize(
    "name", ["a\tb", "a\u2028b", "#{pid}", "#(touch ran)", 'it\'s "x"', FORGED]
)
def test_folder_name_is_shown_as_it_is(tmux: Tmux, name: str) -> None:
    folder = tmux.home / name
    folder.mkdir(parents=True)
    tmux.start("here", "work")
    _enter(tmux, folder)
    tmux.find()
    assert tmux.columns == [["work:0", "main", "sh", f"~/{' '.join(name.split())}"]]
    assert not list(tmux.home.rglob("ran"))


@pytest.mark.parametrize("name", ["a\tb", "a\nb", "a\x1b[31mb", "#{pid}", "it's $HOME", FORGED])
def test_window_name_is_one_column(tmux: Tmux, name: str) -> None:
    tmux.start("here", "work", "-c", str(tmux.home), name=name)
    tmux.find()
    # How some characters look depends on the version of tmux.
    assert [[row[0], *row[2:]] for row in tmux.columns] == [["work:0", "sh", "~"]]
    assert tmux.rows[0].isprintable()


@pytest.mark.parametrize("name", ["odd\tone", "odd\none", f"odd{FORGED}"])
def test_program_name_is_one_column(tmux: Tmux, name: str) -> None:
    tmux.start("here", "work", "-c", str(tmux.home))
    (tmux.home / "odd.py").write_text(f"import os; os.execv('/bin/sh', [{name!r}])")
    tmux.type("here", "work", "exec python3 odd.py")
    tmux.wait(lambda: "odd" in tmux.show("here", "work", "#{pane_current_command}"), "no program")
    tmux.find()
    assert tmux.columns == [["work:0", "main", " ".join(name.split()), "~"]]


def test_name_in_another_locale(tmux: Tmux) -> None:
    tmux.start("here", "work", name="caf\u00e9")
    tmux.env["LC_ALL"] = "C"
    tmux.find()
    assert tmux.columns[0][1] == "caf\u00e9"


def test_folder_next_to_the_home_folder_is_not_shortened(tmux: Tmux) -> None:
    folder = Path(f"{tmux.home}-old")
    folder.mkdir()
    tmux.start("here", "work")
    _enter(tmux, folder)
    tmux.find()
    assert tmux.columns[0][-1] == str(folder)


def test_socket_folder_that_others_can_write(tmux: Tmux) -> None:
    tmux.start("here", "work")
    tmux.sockets.chmod(0o777)
    assert tmux.find().errors == _unsafe(tmux)
    assert not (tmux.home / "rows").exists()


def test_socket_folder_of_another_user(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    another = os.getuid() + 1
    (tmp_path / f"tmux-{another}").mkdir(mode=0o700)
    monkeypatch.setattr(os, "getuid", lambda: another)
    with pytest.raises(servers.TmuxError, match="has unsafe permissions"):
        servers.read({"TMUX_TMPDIR": str(tmp_path)})


def test_socket_folder_that_is_a_link(tmux: Tmux) -> None:
    tmux.start("here", "work")
    tmux.sockets.rename(tmux.home / "elsewhere")
    tmux.sockets.symlink_to(tmux.home / "elsewhere")
    assert tmux.find().errors == _unsafe(tmux)


def test_server_around_can_have_its_socket_elsewhere(tmux: Tmux) -> None:
    tmux.start("../outside", "work")
    tmux.start("there", "far")
    terminal = tmux.attached("../outside", "work")
    tmux.find(tty(terminal), server="../outside")
    assert [row[:2] for row in tmux.columns] == [
        ["●", f"{tmux.sockets.parent}/outside"],
        ["there", "far:0"],
    ]


def test_server_around_does_not_make_the_folder_safe(tmux: Tmux) -> None:
    tmux.start("../outside", "work")
    terminal = tmux.attached("../outside", "work")
    tmux.sockets.chmod(0o777)
    result = tmux.find(tty(terminal), server="../outside")
    assert result.errors == f"{_unsafe(tmux)}Esc closes this.\n"


def test_server_around_that_hangs(tmux: Tmux) -> None:
    tmux.start("here", "work")
    tmux.start("there", "far")
    tmux.freeze("here")
    result = tmux.find("/dev/pts/0")
    assert f"tmux on {tmux.sockets}/here does not answer\n" in result.errors


def test_no_server(tmux: Tmux) -> None:
    result = tmux.find()
    assert (result.status, result.errors) == (
        1,
        "tmux-windows: there is no tmux window to go to\n",
    )


def test_fzf_is_missing(tmux: Tmux) -> None:
    tmux.start("here", "work")
    tmux.no_fzf()
    assert tmux.find().errors == "tmux-windows: fzf is not installed\n"


def test_preview_is_the_screen_of_the_window(tmux: Tmux) -> None:
    tmux.real_fzf()
    tmux.start("here", "work")
    tmux.type("here", "work", "echo on''screen")
    terminal = tmux.terminal()
    terminal.type(str(COMMAND))
    terminal.shows("onscreen")


def _enter(tmux: Tmux, folder: Path) -> None:
    """Let the shell of `work` go to a folder."""
    (tmux.home / "go").symlink_to(folder)
    tmux.type("here", "work", "cd -P ~/go && touch ~/entered")
    tmux.wait((tmux.home / "entered").exists, "the shell is not in the folder")


def _unsafe(tmux: Tmux) -> str:
    return f"tmux-windows: the socket folder {tmux.sockets} has unsafe permissions\n"
