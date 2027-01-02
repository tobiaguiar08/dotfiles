"""Flags, arguments and the version."""

import pytest

from support.hyprland import Computer, Session


@pytest.mark.parametrize(
    "arguments",
    [
        ("bogus",),
        ("--stat",),
        ("windows", "1"),
        ("windows", "--workspace", ""),
        ("windows", "--workspace", "10"),
        ("windows", "--fields", "nope"),
        ("binds", "--key", ""),
        ("binds", "--key", "ALT+"),
        ("binds", "--key", "HYPER+B"),
        ("binds", "--key", "ALT+?"),
    ],
)
def test_wrong_usage(computer: Computer, session: Session, arguments: tuple[str, ...]) -> None:
    result = computer.axi(*arguments)
    assert (result.status, result.output.startswith("error: ")) == (2, True)


@pytest.mark.parametrize("flag", ["-v", "-V", "--version"])
def test_version_is_bare(computer: Computer, flag: str) -> None:
    assert computer.axi(flag).output == "0.1.0\n"
