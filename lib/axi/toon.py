"""Encode documents as TOON, https://toonformat.dev (specification 4.4).

Covers the shapes that the commands print: one object whose values are scalars,
lists of scalars, or lists of flat objects with the same keys. Anything else
raises TypeError instead of printing text that a reader could misunderstand.
"""

import re
from collections.abc import Iterator, Mapping, Sequence

Scalar = str | int | bool | None
Row = Mapping[str, Scalar]
Value = Scalar | Sequence[Scalar] | Sequence[Row]
Document = Mapping[str, Value]

_BARE_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_.]*")
_NUMBER = re.compile(r"[+-]?[0-9]+(\.[0-9]+)?(e[+-]?[0-9]+)?", re.IGNORECASE)
_MUST_QUOTE = re.compile(r'[:"\\\[\]{},\x00-\x1f]')
_ESCAPES = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t"}
# TOON prints these as they are, but a terminal can act on them or show the
# text in another order: DEL, the C1 controls and the bidirectional marks.
# Surrogates cannot be encoded as UTF-8.
_UNSAFE = re.compile("[\x7f-\x9f\u200e\u200f\u202a-\u202e\u2066-\u2069\ud800-\udfff]")


def encode(document: Document) -> str:
    return "\n".join(line for name, value in document.items() for line in _field(_key(name), value))


def _field(key: str, value: Value) -> Iterator[str]:
    if isinstance(value, list | tuple):
        yield from _list(key, value)
    else:
        yield f"{key}: {_scalar(value)}"


def _list(key: str, items: Sequence[Scalar] | Sequence[Row]) -> Iterator[str]:
    if not items:
        yield f"{key}: []"
        return
    rows = [item for item in items if isinstance(item, Mapping)]
    if not rows:
        cells = ",".join(_scalar(item) for item in items)
        yield f"{key}[{len(items)}]: {cells}"
        return
    names = list(rows[0])
    if not names or len(rows) != len(items) or any(set(row) != set(names) for row in rows):
        raise TypeError(f"{key}: rows must be objects with the same keys")
    yield f"{key}[{len(rows)}]{{{','.join(map(_key, names))}}}:"
    for row in rows:
        yield "  " + ",".join(_scalar(row[name]) for name in names)


def _key(name: str) -> str:
    return name if _BARE_KEY.fullmatch(name) else _quote(name)


def _scalar(value: object) -> str:
    match value:
        case None:
            return "null"
        case bool():
            return "true" if value else "false"
        case int():
            return str(value)
        case str():
            return _string(value)
    raise TypeError(f"cannot print {type(value).__name__}")


def _string(text: str) -> str:
    text = _UNSAFE.sub("\N{REPLACEMENT CHARACTER}", text)
    bare = (
        text
        and text == text.strip(" ")
        and text not in ("true", "false", "null")
        and text[0] not in "-#"
        and not _NUMBER.fullmatch(text)
        and not _MUST_QUOTE.search(text)
    )
    return text if bare else _quote(text)


def _quote(text: str) -> str:
    escaped = "".join(
        _ESCAPES.get(char) or (f"\\u{ord(char):04x}" if char < " " else char) for char in text
    )
    return f'"{escaped}"'
