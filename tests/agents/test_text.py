import pytest

from agent_sessions import text


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("a\tb\nc  d ", "a b c d"),
        ("\x1b[31mred", "\ufffd[31mred"),
        ("a\u2028b\x85c\x00", "a b c\ufffd"),
        ("\u202eabc", "\ufffdabc"),
    ],
)
def test_line_is_one_row_without_control_characters(given: str, expected: str) -> None:
    assert text.line(given) == expected
