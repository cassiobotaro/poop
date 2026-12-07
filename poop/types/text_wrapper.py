"""`TextWrapper`, `textwrap.TextWrapper` as a POOP object.

Reached as `Textwrap.TextWrapper`
(`doc/adr/0104-textwrap-is-an-injected-class-mirroring-the-textwrap-module.md`).
It wraps a native wrapper and answers `wrap` and `fill` as messages. Its
thirteen settings are messages too, as `range`'s `start` is: a module's
constants are attributes, a value's fields are messages. They are fixed when
the wrapper is made, so a different setting is a new wrapper.
"""

import textwrap
from typing import TYPE_CHECKING, Any

from poop.types import mirrors
from poop.types._argument import a_text, an_int, text_like
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.boolean import to_boolean
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass


# Python's defaults, in `TextWrapper.__init__`'s order; `max_lines` and
# `placeholder` are keyword-only there and here.
_DEFAULTS: dict[str, object] = {
    "width": 70,
    "initial_indent": "",
    "subsequent_indent": "",
    "expand_tabs": True,
    "replace_whitespace": True,
    "fix_sentence_endings": False,
    "break_long_words": True,
    "drop_whitespace": True,
    "break_on_hyphens": True,
    "tabsize": 8,
    "max_lines": None,
    "placeholder": " [...]",
}

_TEXTS = frozenset({"initial_indent", "subsequent_indent", "placeholder"})
_INTS = frozenset({"width", "tabsize", "max_lines"})


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is the native's
    """`fn`'s answer, with `textwrap`'s refusal raised as its mirror.

    `textwrap` refuses a value with sentences that name the setting, never a
    call (`invalid width 0 (must be > 0)`, `placeholder too large for max
    width`), so they pass through unchanged (ADR 38).
    """
    try:
        return fn(*args, **kwargs)
    except ValueError as exc:
        raise mirrors.ValueError(str(exc)) from None


def a_str(value: object, selector: str) -> str:
    return text_like(value, selector, "a str", (str,))


def options(selector: str, given: dict[str, object]) -> dict[str, object]:
    """The native settings behind `given`, each guarded, the absent left out.

    An absent setting is one the program did not write, so `textwrap` applies
    its own default: no copy of the defaults is passed along.
    """
    natives: dict[str, object] = {}
    for name, value in given.items():
        if name not in _DEFAULTS:
            raise mirrors.TypeError(f"#{selector} has no setting named {name}")
        if _is_absent(value):
            continue
        if name in _TEXTS:
            natives[name] = a_text(value, selector, name, "")
        elif name in _INTS:
            natives[name] = an_int(value, selector, name)
        else:
            natives[name] = _unwrap_bool(value, bool(_DEFAULTS[name]))
    return natives


class TextWrapper(Object, name="TextWrapper"):
    """A text wrapper: `Textwrap.TextWrapper(width=40).fill(text)`."""

    __slots__ = ("_wrapper",)

    def __init__(  # noqa: PLR0913, PLR0917 — Python's signature, setting for setting
        self,
        width: Int | None = None,
        initial_indent: Str | None = None,
        subsequent_indent: Str | None = None,
        expand_tabs: Boolean | NoneClass | None = None,
        replace_whitespace: Boolean | NoneClass | None = None,
        fix_sentence_endings: Boolean | NoneClass | None = None,
        break_long_words: Boolean | NoneClass | None = None,
        drop_whitespace: Boolean | NoneClass | None = None,
        break_on_hyphens: Boolean | NoneClass | None = None,
        tabsize: Int | None = None,
        *,
        max_lines: Int | NoneClass | None = None,
        placeholder: Str | None = None,
    ) -> None:
        settings = options(
            "TextWrapper",
            {
                "width": width,
                "initial_indent": initial_indent,
                "subsequent_indent": subsequent_indent,
                "expand_tabs": expand_tabs,
                "replace_whitespace": replace_whitespace,
                "fix_sentence_endings": fix_sentence_endings,
                "break_long_words": break_long_words,
                "drop_whitespace": drop_whitespace,
                "break_on_hyphens": break_on_hyphens,
                "tabsize": tabsize,
                "max_lines": max_lines,
                "placeholder": placeholder,
            },
        )
        self._wrapper = textwrap.TextWrapper(**settings)  # ty: ignore[invalid-argument-type]

    def wrap(self, text: Str) -> List:
        lines = answer(self._wrapper.wrap, a_str(text, "wrap"))
        return List(*(Str(line) for line in lines))

    def fill(self, text: Str) -> Str:
        return Str(answer(self._wrapper.fill, a_str(text, "fill")))

    # The settings, as `textwrap.TextWrapper`'s attributes name them.

    def width(self) -> Int:
        return Int(self._wrapper.width)

    def initial_indent(self) -> Str:
        return Str(self._wrapper.initial_indent)

    def subsequent_indent(self) -> Str:
        return Str(self._wrapper.subsequent_indent)

    def expand_tabs(self) -> Boolean:
        return to_boolean(self._wrapper.expand_tabs)

    def replace_whitespace(self) -> Boolean:
        return to_boolean(self._wrapper.replace_whitespace)

    def fix_sentence_endings(self) -> Boolean:
        return to_boolean(self._wrapper.fix_sentence_endings)

    def break_long_words(self) -> Boolean:
        return to_boolean(self._wrapper.break_long_words)

    def drop_whitespace(self) -> Boolean:
        return to_boolean(self._wrapper.drop_whitespace)

    def break_on_hyphens(self) -> Boolean:
        return to_boolean(self._wrapper.break_on_hyphens)

    def tabsize(self) -> Int:
        return Int(self._wrapper.tabsize)

    def max_lines(self) -> Int | NoneClass:
        lines = self._wrapper.max_lines
        return none if lines is None else Int(lines)

    def placeholder(self) -> Str:
        return Str(self._wrapper.placeholder)

    def __str__(self) -> str:
        # The settings that differ from Python's defaults, width always.
        shown = [f"width={self._wrapper.width!r}"]
        for name, default in _DEFAULTS.items():
            value = getattr(self._wrapper, name)
            if name != "width" and value != default:
                shown.append(f"{name}={value!r}")
        return f"TextWrapper({', '.join(shown)})"

    def __repr__(self) -> str:
        return str(self)
