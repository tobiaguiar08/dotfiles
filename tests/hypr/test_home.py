"""The view without a command."""

from support.hyprland import Computer, Session, monitor, window, workspace


def test_home_names_the_command_first(computer: Computer, session: Session) -> None:
    assert computer.axi().output.startswith("bin: ")


def test_monitors_from_left_to_right(computer: Computer, session: Session) -> None:
    session.answers["j/monitors all"] = [
        monitor("right", 1920, "4", dpmsStatus=False),
        monitor("left", 0, "1", focused=True),
        monitor("off", 3840, "", disabled=True),
        monitor("covered", 2000, "2", specialWorkspace={"name": "special:magic"}),
    ]
    assert (
        """\
monitors[4]{monitor,state,visible_workspace,focused}:
  left,on,"1",true
  right,asleep,"4",false
  covered,on,"special:magic",false
  off,disabled,none,false
"""
        in computer.axi().output
    )


def test_windows_are_counted_by_workspace(computer: Computer, session: Session) -> None:
    session.answers["j/workspaces"] = [
        workspace("2", "left"),
        workspace("special:magic", "left"),
        workspace("10", "left"),
        workspace("1", "left"),
    ]
    session.answers["j/clients"] = [
        window("0x1", 2, 0),
        window("0x2", 2, 1),
        window("0x3", "special:magic", 2),
    ]
    output = computer.axi().output
    assert 'count: "1 monitors, 3 windows"' in output
    assert '  "1",left,0\n  "2",left,2\n  "10",left,0\n  "special:magic",left,1\n' in output


def test_no_config_error(computer: Computer, session: Session) -> None:
    assert "config_errors: []\n" in computer.axi().output


def test_config_errors_are_shown(computer: Computer, session: Session) -> None:
    session.answers["j/configerrors"] = ["rules.lua:3: no such field"]
    assert 'config_errors[1]: "rules.lua:3: no such field"\n' in computer.axi().output
