"""Key bindings, written and looked up as people say them: ALT+SHIFT+B."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from axi.command import UsageError
from hypr_axi.connection import Fields, Hyprland

# The bits of `modmask`, in the order of the usual notation.
_MODIFIERS = {
    "SUPER": 64,
    "CTRL": 4,
    "ALT": 8,
    "SHIFT": 1,
    "CAPS": 2,
    "MOD2": 16,
    "MOD3": 32,
    "MOD5": 128,
}

# Other ways to write a key, and the xkb name that stands for all of them.
_SYNONYMS = {
    "`": "grave",
    "-": "minus",
    "=": "equal",
    "[": "bracketleft",
    "]": "bracketright",
    "\\": "backslash",
    ";": "semicolon",
    "'": "apostrophe",
    ",": "comma",
    ".": "period",
    "/": "slash",
    "enter": "return",
    "esc": "escape",
    "del": "delete",
    "page_up": "prior",
    "page_down": "next",
}
# Keys that are recognised also when no binding uses them.
_KNOWN = re.compile(
    r"[a-z0-9]|f[0-9]{1,2}|code:[0-9]+|mouse:[0-9]+|mouse_(up|down|left|right)"
    r"|left|right|up|down|home|end|insert|space|tab|backspace|print|pause|menu"
)


@dataclass(frozen=True, slots=True)
class Combination:
    modifiers: int
    key: str

    def __str__(self) -> str:
        held = [name for name, bit in _MODIFIERS.items() if self.modifiers & bit]
        return "+".join([*held, self.key])

    @property
    def xkb_name(self) -> str:
        name = self.key.lower()
        return _SYNONYMS.get(name, name)

    def matches(self, other: "Combination") -> bool:
        return (self.modifiers, self.xkb_name) == (other.modifiers, other.xkb_name)


@dataclass(frozen=True, slots=True)
class Bind:
    combination: Combination
    label: str
    submap: str
    locked: bool
    release: bool
    long_press: bool
    dispatcher: str
    # Bound to a key code or to every key, so the name does not tell which keys.
    unnamed: bool
    catch_all: bool

    def may_match(self, wanted: Combination) -> bool:
        same_modifiers = self.combination.modifiers == wanted.modifiers
        return self.catch_all or (self.unnamed and same_modifiers)


def read_binds(hyprland: Hyprland) -> list[Bind]:
    return [_bind(item) for item in hyprland.objects("binds")]


def _bind(item: Fields) -> Bind:
    dispatcher = item.text("dispatcher")
    return Bind(
        combination=Combination(item.number("modmask"), _key(item)),
        label=item.text("description") or f"no label, runs {dispatcher}",
        submap=item.text("submap"),
        locked=item.flag("locked"),
        release=item.flag("release"),
        long_press=item.flag("longPress"),
        dispatcher=dispatcher,
        unnamed=not item.text("key"),
        catch_all=item.flag("catch_all"),
    )


def _key(item: Fields) -> str:
    if item.flag("catch_all"):
        return "any key"
    return item.text("key") or f"code:{item.number('keycode')}"


def parse_combination(text: str) -> Combination:
    *held, key = (part.strip() for part in text.split("+"))
    names = [name.upper() for name in held]
    unknown = [name for name in names if name not in _MODIFIERS]
    if unknown or not key:
        raise UsageError(
            f"{text!r} is not a key combination such as ALT+SHIFT+B",
            [f"modifiers: {', '.join(_MODIFIERS)}"],
        )
    return Combination(sum(_MODIFIERS[name] for name in set(names)), key)


def require_known_key(wanted: Combination, binds: Sequence[Bind]) -> None:
    """Refuse a name that could be a bound key under another name."""
    name = wanted.xkb_name
    used = {bind.combination.xkb_name for bind in binds}
    if name not in used | set(_SYNONYMS.values()) and not _KNOWN.fullmatch(name):
        raise UsageError(
            f"unknown key name {wanted.key!r}, so it is not known whether it has a binding",
            ["Use the xkb name, such as grave or Return. Run `hypr-axi binds` for those in use"],
        )
