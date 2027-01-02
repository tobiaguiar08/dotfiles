"""Which session is asked, and what happens when it does not answer as expected."""

import pytest

from support.hyprland import Computer, Session, bind, window


def test_without_hyprland(computer: Computer) -> None:
    result = computer.axi()
    assert (result.status, 'error: "Hyprland is not running' in result.output) == (1, True)


def test_variable_of_an_ended_session(computer: Computer, session: Session) -> None:
    computer.start("ended").stop()
    session.answers["j/binds"] = [bind(8, "B", "browser")]
    result = computer.axi("binds", HYPRLAND_INSTANCE_SIGNATURE="ended")
    assert (result.status, "ALT+B,browser" in result.output) == (0, True)


def test_variable_picks_one_of_several(computer: Computer, session: Session) -> None:
    computer.start("two").answers["j/binds"] = [bind(8, "B", "from two")]
    result = computer.axi("binds", HYPRLAND_INSTANCE_SIGNATURE="two")
    assert "ALT+B,from two" in result.output


def test_several_sessions_are_not_guessed(computer: Computer, session: Session) -> None:
    computer.start("two")
    result = computer.axi("binds")
    assert result.status == 1
    assert "HYPRLAND_INSTANCE_SIGNATURE=two hypr-axi" in result.output


@pytest.mark.parametrize("full", [False, True])
def test_no_other_session_answers_for_one_that_hangs(
    computer: Computer, session: Session, full: bool
) -> None:
    hung = computer.start("hung")
    hung.hang()
    if full:
        hung.fill_queue()
    result = computer.axi("windows", HYPRLAND_INSTANCE_SIGNATURE="hung")
    assert (result.status, "did not answer within 3 s" in result.output) == (1, True)


@pytest.mark.parametrize(
    "answer",
    [
        "unknown request",
        "",
        {},
        [7],
        [{}],
        [{**window("0x1", 1, 0), "title": None}],
        [{**window("0x1", 1, 0), "floating": 0}],
        [{**window("0x1", 1, 0), "pid": "42"}],
        [{**window("0x1", 1, 0), "pid": True}],
        [{**window("0x1", 1, 0), "workspace": "1"}],
    ],
)
def test_unknown_answer_is_not_an_empty_desktop(
    computer: Computer, session: Session, answer: object
) -> None:
    session.answers["j/clients"] = answer
    result = computer.axi("windows")
    assert (result.status, result.output.startswith("error: ")) == (1, True)
    assert "internal error" not in result.output


def test_config_errors_that_are_not_text(computer: Computer, session: Session) -> None:
    session.answers["j/configerrors"] = [None]
    assert computer.axi().status == 1
