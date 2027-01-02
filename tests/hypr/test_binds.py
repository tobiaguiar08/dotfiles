import pytest

from support.hyprland import Computer, Session, bind


def test_keys_are_written_as_people_say_them(computer: Computer, session: Session) -> None:
    session.answers["j/binds"] = [
        bind(0, "Print", "screenshot"),
        bind(64 | 4 | 8 | 1, "K", "everything"),
        bind(8, "", "by code", keycode=36),
        bind(0, "", "rest", catch_all=True),
        bind(8, "X"),
    ]
    assert (
        computer.axi("binds").output
        == """\
count: 5 of 5 key bindings
binds[5]{key,label}:
  Print,screenshot
  SUPER+CTRL+ALT+SHIFT+K,everything
  "ALT+code:36",by code
  any key,rest
  ALT+X,"no label, runs HL.Dispatcher(exec_cmd)"
"""
    )


@pytest.mark.parametrize("key", ["ALT+SHIFT+slash", "shift+alt+/", "Shift + Alt + SLASH"])
def test_key_in_other_words(computer: Computer, session: Session, key: str) -> None:
    session.answers["j/binds"] = [bind(8, "slash", "no"), bind(9, "slash", "yes")]
    output = computer.axi("binds", "--key", key).output
    assert output == "count: 1 of 2 key bindings\nbinds[1]{key,label}:\n  ALT+SHIFT+slash,yes\n"


def test_free_key(computer: Computer, session: Session) -> None:
    session.answers["j/binds"] = [bind(8, "B", "browser")]
    result = computer.axi("binds", "--key", "SUPER+B")
    assert (result.status, "note: SUPER+B has no binding" in result.output) == (0, True)


def test_more_columns(computer: Computer, session: Session) -> None:
    session.answers["j/binds"] = [bind(8, "B", "browser", submap="resize", locked=True)]
    output = computer.axi("binds", "--fields", "submap,works_when_locked").output
    assert "ALT+B,browser,resize,true\n" in output


@pytest.mark.parametrize(
    ("bound", "asked"),
    [
        ("grave", "`"),
        ("slash", "/"),
        ("Return", "Enter"),
        ("Escape", "esc"),
        ("Prior", "Page_Up"),
        ("Page_Up", "prior"),
        ("mouse:272", "mouse:272"),
        ("XF86AudioMute", "xf86audiomute"),
    ],
)
def test_other_name_of_a_bound_key(
    computer: Computer, session: Session, bound: str, asked: str
) -> None:
    session.answers["j/binds"] = [bind(8, bound, "found")]
    assert ",found\n" in computer.axi("binds", "--key", f"ALT+{asked}").output


def test_unknown_name_is_not_called_free(computer: Computer, session: Session) -> None:
    session.answers["j/binds"] = [bind(8, "grave", "scratch")]
    result = computer.axi("binds", "--key", "ALT+backtick")
    assert (result.status, "unknown key name 'backtick'" in result.output) == (2, True)


@pytest.mark.parametrize(
    ("other", "listed"),
    [
        (bind(8, "", "maybe", keycode=36), True),
        (bind(0, "", "maybe", catch_all=True), True),
        (bind(1, "", "maybe", keycode=36), False),
    ],
)
def test_binding_without_a_name_may_be_the_key(
    computer: Computer, session: Session, other: dict[str, object], listed: bool
) -> None:
    session.answers["j/binds"] = [other]
    output = computer.axi("binds", "--key", "ALT+Return").output
    assert (",maybe" in output, "has no binding" in output) == (listed, not listed)


def test_submap_is_shown_when_there_is_one(computer: Computer, session: Session) -> None:
    session.answers["j/binds"] = [bind(8, "B", "smaller", submap="resize")]
    output = computer.axi("binds", "--key", "ALT+B").output
    assert "{key,label,submap}:\n  ALT+B,smaller,resize\n" in output
