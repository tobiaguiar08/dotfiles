"""Focus and move: only after the user agrees, and only reported when it happened."""

from collections.abc import Iterator
from contextlib import contextmanager

import pytest

from axi.command import CommandError
from hypr_axi.actions import focus_window, focus_workspace, move_window
from hypr_axi.connection import Hyprland
from support.hyprland import Computer, Session, monitor, window, workspace

FOCUS = "dispatch hl.dsp.focus({ window = 'address:0x2' })"
SHOW = "dispatch hl.dsp.focus({ workspace = '5' })"


def move(address: str) -> str:
    return (
        "dispatch hl.dsp.window.move({ workspace = '5', "
        f"window = 'address:{address}', follow = false }})"
    )


class User:
    """Answers the question, and remembers that it was asked."""

    def __init__(self, *, agrees: bool) -> None:
        self._agrees = agrees
        self.asked = 0

    @contextmanager
    def ask(self, _title: str, _detail: str) -> Iterator[None]:
        self.asked += 1
        if not self._agrees:
            raise CommandError("refused")
        yield


@pytest.fixture
def hyprland(session: Session) -> Hyprland:
    """0x1 has the focus, 0x2 does not. Every dispatcher answers ok and does nothing."""
    session.answers["j/clients"] = [window("0x1", 1, 0), window("0x2", 2, 1)]
    session.answers["j/activewindow"] = window("0x1", 1, 0)
    for request in (FOCUS, SHOW, move("0x1"), move("0x2")):
        session.answers[request] = "ok"
    return Hyprland(session.path)


def dispatched(session: Session) -> list[str]:
    return [request for request in session.requests if request.startswith("dispatch")]


def moves(session: Session, address: str) -> None:
    others = {"0x1": window("0x2", 2, 1), "0x2": window("0x1", 1, 0)}
    after = [window(address, 5, 1), others[address]]
    session.effects[move(address)] = lambda: session.answers.update({"j/clients": after})


def test_focus(session: Session, hyprland: Hyprland) -> None:
    user = User(agrees=True)
    session.effects[FOCUS] = lambda: session.answers.update({"j/activewindow": window("0x2", 2, 0)})
    result = focus_window(hyprland, "0x2", user.ask)
    assert (result["result"], user.asked, dispatched(session)) == ("focused", 1, [FOCUS])


def test_show_workspace(session: Session, hyprland: Hyprland) -> None:
    session.effects[SHOW] = lambda: session.answers.update(
        {"j/monitors all": [monitor("left", 0, "5", focused=True)]}
    )
    result = focus_workspace(hyprland, 5, User(agrees=True).ask)
    assert (result["result"], dispatched(session)) == ("focused", [SHOW])


def test_nothing_changes_without_consent(session: Session, hyprland: Hyprland) -> None:
    ask = User(agrees=False).ask
    with pytest.raises(CommandError, match="refused"):
        focus_window(hyprland, "0x2", ask)
    with pytest.raises(CommandError, match="refused"):
        focus_workspace(hyprland, 5, ask)
    with pytest.raises(CommandError, match="refused"):
        move_window(hyprland, "0x1", 5, ask)
    assert dispatched(session) == []


def test_user_is_not_asked_when_there_is_nothing_to_do(
    session: Session, hyprland: Hyprland
) -> None:
    user = User(agrees=True)
    results = [
        focus_window(hyprland, "0x1", user.ask),
        focus_workspace(hyprland, 1, user.ask),
        move_window(hyprland, "0x1", 1, user.ask),
    ]
    assert all("nothing changed" in str(result["result"]) for result in results)
    assert (user.asked, dispatched(session)) == (0, [])


def test_window_without_the_focus_moves_at_once(session: Session, hyprland: Hyprland) -> None:
    user = User(agrees=False)
    moves(session, "0x2")
    result = move_window(hyprland, "0x2", 5, user.ask)
    assert (result["result"], result["workspace"], user.asked) == ("moved", "5", 0)


def test_focused_window_moves_after_consent(session: Session, hyprland: Hyprland) -> None:
    user = User(agrees=True)
    moves(session, "0x1")
    assert move_window(hyprland, "0x1", 5, user.ask)["result"] == "moved"
    assert user.asked == 1


def test_ok_without_an_effect_is_an_error(hyprland: Hyprland) -> None:
    ask = User(agrees=True).ask
    with pytest.raises(CommandError, match="did not give the focus"):
        focus_window(hyprland, "0x2", ask)
    with pytest.raises(CommandError, match="did not show"):
        focus_workspace(hyprland, 5, ask)
    with pytest.raises(CommandError, match="did not move"):
        move_window(hyprland, "0x2", 5, ask)


@pytest.mark.parametrize("now", [[], [window("0x1", 1, 0, pid=7), window("0x2", 2, 1, pid=7)]])
@pytest.mark.parametrize(("address", "act"), [("0x2", "focus"), ("0x1", "move")])
def test_window_closed_while_the_user_was_asked(
    session: Session, hyprland: Hyprland, now: list[object], address: str, act: str
) -> None:
    @contextmanager
    def ask(_title: str, _detail: str) -> Iterator[None]:
        session.answers["j/clients"] = now
        yield

    with pytest.raises(CommandError, match=r"no window has the address|is another window now"):
        if act == "focus":
            focus_window(hyprland, address, ask)
        else:
            move_window(hyprland, address, 5, ask)
    assert dispatched(session) == []


def test_group_takes_its_focused_tab_along(session: Session, hyprland: Hyprland) -> None:
    group = ["0x1", "0x2"]
    session.answers["j/clients"] = [
        window("0x1", 1, 0, grouped=group),
        window("0x2", 1, 1, grouped=group),
    ]
    with pytest.raises(CommandError, match="refused"):
        move_window(hyprland, "0x2", 5, User(agrees=False).ask)
    assert dispatched(session) == []


@pytest.mark.parametrize(("place", "covered"), [(None, True), ("left", True), ("right", False)])
def test_workspace_below_a_special_one(
    session: Session, hyprland: Hyprland, place: str | None, covered: bool
) -> None:
    scratch = {"name": "special:scratch"}
    session.answers["j/monitors all"] = [
        monitor("left", 0, "1", focused=True, specialWorkspace=scratch),
        monitor("right", 1920, "2"),
    ]
    session.answers["j/workspaces"] = [workspace("5", place)] if place else []
    user = User(agrees=False)
    with pytest.raises(CommandError, match="covers that monitor" if covered else "refused"):
        focus_workspace(hyprland, 5, user.ask)
    assert (user.asked, dispatched(session)) == (0 if covered else 1, [])


def test_special_workspace_has_the_focus(session: Session, hyprland: Hyprland) -> None:
    session.answers["j/monitors all"] = [
        monitor("left", 0, "5", focused=True, specialWorkspace={"name": "special:scratch"})
    ]
    with pytest.raises(CommandError, match="covers that monitor"):
        focus_workspace(hyprland, 5, User(agrees=True).ask)


def test_old_hyprland(session: Session, hyprland: Hyprland) -> None:
    session.answers["j/version"] = {"version": "0.53.3"}
    user = User(agrees=True)
    with pytest.raises(CommandError, match=r"needs Hyprland 0\.55"):
        move_window(hyprland, "0x1", 5, user.ask)
    assert (user.asked, dispatched(session)) == (0, [])


@pytest.mark.parametrize(
    "arguments",
    [("focus", "0x2"), ("focus", "--workspace", "5"), ("move", "0x1", "--workspace", "5")],
)
def test_commands_ask_the_real_focus_request(
    computer: Computer, session: Session, hyprland: Hyprland, arguments: tuple[str, ...]
) -> None:
    result = computer.axi(*arguments)
    assert (result.status, "unknown whether the user is typing" in result.output) == (1, True)
    assert dispatched(session) == []


@pytest.mark.parametrize(
    "arguments",
    [
        ("focus",),
        ("focus", "0x1", "--workspace", "5"),
        ("focus", "0x1' }) os.execute('true"),
        ("focus", "0X1"),
        ("focus", "0x1\n"),
        ("focus", "--workspace", "0"),
        ("focus", "--workspace", "special:magic"),
        ("focus", "--workspace", ""),
        ("move", "0x1"),
        ("move", "--workspace", "5"),
        ("move", "editor", "--workspace", "5"),
        ("move", "0x1", "--workspace", "5' })"),
        ("move", "0x1", "--workspace", "10"),
        ("move", "0x1", "--workspace", "٣"),
    ],
)
def test_only_checked_values_reach_hyprland(
    computer: Computer, session: Session, arguments: tuple[str, ...]
) -> None:
    result = computer.axi(*arguments)
    assert (result.status, session.requests) == (2, [])


@pytest.mark.parametrize("command", [("focus", "0x1"), ("move", "0x1", "--workspace", "5")])
def test_only_in_the_session_of_the_caller(
    computer: Computer, session: Session, command: tuple[str, ...]
) -> None:
    computer.start("ended").stop()
    result = computer.axi(*command, HYPRLAND_INSTANCE_SIGNATURE="ended")
    assert (result.status, session.requests) == (1, [])


def test_command_moves_a_window(computer: Computer, session: Session, hyprland: Hyprland) -> None:
    moves(session, "0x2")
    result = computer.axi("move", "0x2", "--workspace", "5")
    assert (result.status, result.output) == (
        0,
        'result: moved\naddress: 0x2\nworkspace: "5"\nfocused: false\n',
    )
