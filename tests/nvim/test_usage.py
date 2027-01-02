"""Flags, arguments and the version."""

import pytest

from support.desktop import Desktop


@pytest.mark.parametrize(
    "arguments",
    [
        ("--stat",),
        ("bogus",),
        ("lsp", "--severity", "warn"),
        ("lsp", "work"),
        ("diagnostics", "--sev", "warn"),
        ("diagnostics", "--severity", "bad"),
        ("diagnostics", "--limit", "0"),
        ("--fields", "nope"),
        ("--fields", "pid", "lsp"),
        ("diagnostics", "--file", ""),
    ],
)
def test_wrong_usage(desktop: Desktop, arguments: tuple[str, ...]) -> None:
    result = desktop.axi(*arguments)
    assert (result.status, result.output.startswith("error: ")) == (2, True)


def test_unknown_flag_lists_those_of_the_subcommand(desktop: Desktop) -> None:
    output = desktop.axi("lsp", "--stat", "closed").output
    assert (
        output
        == 'error: unknown argument --stat\nhelp[1]: "valid flags for `nvim-axi lsp`: --help"\n'
    )


@pytest.mark.parametrize("flag", ["-v", "-V", "--version"])
def test_version_is_bare(desktop: Desktop, flag: str) -> None:
    assert desktop.axi(flag).output == "0.1.0\n"
