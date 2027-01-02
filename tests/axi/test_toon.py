import pytest

from axi.toon import Row, encode


@pytest.mark.parametrize(
    ("value", "text"),
    [
        ("plain text", "plain text"),
        ("", '""'),
        (" padded ", '" padded "'),
        ("true", '"true"'),
        ("42", '"42"'),
        ("-x", '"-x"'),
        ("# title", '"# title"'),
        ("a:b", '"a:b"'),
        ("a,b", '"a,b"'),
        ("[x]", '"[x]"'),
        ('say "hi"\\', '"say \\"hi\\"\\\\"'),
        ("one\ntwo\x1b[31m", '"one\\ntwo\\u001b[31m"'),
        ("c1 \x9b31m", "c1 \N{REPLACEMENT CHARACTER}31m"),
        ("rtl \u202e", "rtl \N{REPLACEMENT CHARACTER}"),
        (42, "42"),
        (True, "true"),
        (None, "null"),
    ],
)
def test_scalar(value: str | int | None, text: str) -> None:
    assert encode({"key": value}) == f"key: {text}"


def test_rows_share_one_header() -> None:
    rows: list[Row] = [{"id": 1, "name": "a,b"}, {"id": 2, "name": "c"}]
    assert encode({"items": rows}) == 'items[2]{id,name}:\n  1,"a,b"\n  2,c'


def test_list_of_scalars() -> None:
    assert encode({"help": ["one", "two"]}) == "help[2]: one,two"


def test_empty_list() -> None:
    assert encode({"items": []}) == "items: []"


@pytest.mark.parametrize("value", [1.5, b"raw", {"id": 1}])
def test_other_values_are_refused(value: object) -> None:
    with pytest.raises(TypeError):
        encode({"key": value})  # type: ignore[dict-item]


def test_rows_with_different_keys_are_refused() -> None:
    with pytest.raises(TypeError):
        encode({"items": [{"a": 1}, {"b": 2}]})
