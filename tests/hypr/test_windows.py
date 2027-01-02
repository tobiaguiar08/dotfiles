import pytest

from support.hyprland import Computer, Session, window


def test_last_used_first_in_each_workspace(computer: Computer, session: Session) -> None:
    session.answers["j/clients"] = [window("0x1", 2, 0), window("0x2", 1, 2), window("0x3", 1, 1)]
    session.answers["j/activewindow"] = window("0x1", 2, 0)
    assert (
        computer.axi("windows").output
        == """\
count: 3 of 3 windows
windows[3]{address,workspace,class,title,focused}:
  0x3,"1",editor,notes,false
  0x2,"1",editor,notes,false
  0x1,"2",editor,notes,true
"""
    )


def test_nothing_has_the_focus_on_an_empty_workspace(computer: Computer, session: Session) -> None:
    session.answers["j/clients"] = [window("0x1", 2, 0)]
    assert "notes,false\n" in computer.axi("windows").output


def test_only_one_workspace(computer: Computer, session: Session) -> None:
    session.answers["j/clients"] = [window("0x1", 1, 0), window("0x2", 2, 1)]
    output = computer.axi("windows", "--workspace", "2").output
    assert ("count: 1 of 2 windows" in output, "0x2" in output, "0x1" in output) == (
        True,
        True,
        False,
    )


def test_workspace_by_name(computer: Computer, session: Session) -> None:
    session.answers["j/workspaces"] = [{"id": -98, "name": "special:magic", "monitor": "left"}]
    session.answers["j/clients"] = [
        {**window("0x1", 1, 0), "workspace": {"id": -98, "name": "special:magic"}}
    ]
    result = computer.axi("windows", "--workspace", "special:magic")
    assert (result.status, "count: 1 of 1 windows" in result.output) == (0, True)


def test_unused_workspace_is_empty(computer: Computer, session: Session) -> None:
    result = computer.axi("windows", "--workspace", "7")
    assert (result.status, result.output) == (0, "count: 0 of 0 windows\nwindows: []\n")


def test_title_cannot_add_lines_or_control_the_terminal(
    computer: Computer, session: Session
) -> None:
    session.answers["j/clients"] = [window("0x1", 1, 0, title="a\n0x2,1\x1b[2J\x9b")]
    output = computer.axi("windows").output
    assert (len(output.splitlines()), "\x1b" in output, "\x9b" in output) == (3, False, False)


def test_more_columns(computer: Computer, session: Session) -> None:
    session.answers["j/clients"] = [window("0x1", 1, 0, floating=True, fullscreen=2)]
    output = computer.axi("windows", "--fields", "pid,floating,fullscreen").output
    assert "notes,false,42,true,true\n" in output


@pytest.mark.parametrize("name", ["12", "web"])
def test_renamed_workspace_keeps_its_number(
    computer: Computer, session: Session, name: str
) -> None:
    session.answers["j/workspaces"] = [{"id": 12, "name": "web", "monitor": "left"}]
    session.answers["j/clients"] = [
        {**window("0x1", 12, 0), "workspace": {"id": 12, "name": "web"}}
    ]
    output = computer.axi("windows", "--workspace", name).output
    assert "count: 1 of 1 windows" in output


def test_window_that_never_had_the_focus_is_last(computer: Computer, session: Session) -> None:
    session.answers["j/clients"] = [window("0x1", 1, -1), window("0x2", 1, 0)]
    output = computer.axi("windows").output
    assert output.index("0x2") < output.index("0x1")


@pytest.mark.parametrize("field", ["title", "class"])
def test_long_text_is_cut_unless_full(computer: Computer, session: Session, field: str) -> None:
    session.answers["j/clients"] = [{**window("0x1", 1, 0), field: "x" * 900}]
    shortened = computer.axi("windows").output
    full = computer.axi("windows", "--full").output
    assert ("x" * 501 in shortened, "900 chars total" in shortened) == (False, True)
    assert "x" * 900 in full
