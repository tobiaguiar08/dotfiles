"""A config with errors is never loaded."""

import pytest

from axi.command import CommandError
from hypr_axi.config import reload
from hypr_axi.connection import Hyprland
from support.hyprland import Computer, Session


def test_good_config_is_loaded(session: Session) -> None:
    assert reload(Hyprland(session.path), lambda _: []) == {
        "result": "reloaded",
        "config_errors": [],
    }
    assert "reload" in session.requests


def test_bad_config_is_not_loaded(session: Session) -> None:
    with pytest.raises(CommandError, match="not reloaded") as caught:
        reload(Hyprland(session.path), lambda _: ["a.lua:1: wrong"])
    assert caught.value.data == {"config_errors": ["a.lua:1: wrong"]}
    assert "reload" not in session.requests


def test_error_that_only_loading_shows(session: Session) -> None:
    session.answers["j/configerrors"] = ["a.lua:1: wrong"]
    with pytest.raises(CommandError, match="reloaded, but with errors"):
        reload(Hyprland(session.path), lambda _: [])


def test_refused_by_hyprland(session: Session) -> None:
    session.answers["reload"] = "not now"
    with pytest.raises(CommandError, match="refused 'reload': not now"):
        reload(Hyprland(session.path), lambda _: [])


def test_not_loaded_when_it_cannot_be_verified(computer: Computer, session: Session) -> None:
    # The process behind the fake socket is Python, which cannot verify a config.
    result = computer.axi("reload")
    assert (result.status, "cannot verify" in result.output) == (1, True)
    assert "reload" not in session.requests


def test_only_in_the_session_of_the_caller(computer: Computer, session: Session) -> None:
    computer.start("ended").stop()
    result = computer.axi("reload", HYPRLAND_INSTANCE_SIGNATURE="ended")
    assert (result.status, "HYPRLAND_INSTANCE_SIGNATURE=one" in result.output) == (1, True)
    assert session.requests == []


def test_no_answer_to_the_reload_is_not_a_failure_to_reload(session: Session) -> None:
    session.hang()
    with pytest.raises(CommandError, match="unknown whether 'reload' took effect"):
        reload(Hyprland(session.path), lambda _: [])
