import pytest

from axi.command import CommandError, UsageError, run


def fail_with(error: CommandError) -> None:
    def command(_: object) -> dict[str, str]:
        raise error

    run(command)


@pytest.mark.parametrize(("error", "status"), [(CommandError("x"), 1), (UsageError("x"), 2)])
def test_error_sets_the_exit_status(error: CommandError, status: int) -> None:
    with pytest.raises(SystemExit) as end:
        fail_with(error)
    assert end.value.code == status


def test_error_shows_what_is_known_and_what_to_do(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        fail_with(CommandError("incomplete", ["Run again"], {"found": 2}))
    assert capsys.readouterr().out == "error: incomplete\nfound: 2\nhelp[1]: Run again\n"
