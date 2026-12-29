"""`TextWrapper`, `textwrap.TextWrapper` as a POOP object.

Reached as `Textwrap.TextWrapper`
(`doc/adr/0104-textwrap-is-an-injected-class-mirroring-the-textwrap-module.md`).
It wraps a native wrapper and answers `wrap` and `fill` as messages. Its
settings are attributes, as `textwrap.TextWrapper`'s are
(`doc/adr/0114-a-python-attribute-is-an-attribute.md`).
"""

import textwrap
from typing import TYPE_CHECKING, Any, cast

from poop.types import mirrors
from poop.types._argument import a_text, an_int, text_like
from poop.types._bridge import to_poop
from poop.types._hooked import begun, crossing, past
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.list import List
from poop.types.object import Object
from poop.types.string import Str
lazy from poop.types.int import Int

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

# What a wrapper asks itself for: `fill` joins what `wrap` answers.
_HOOKS = {"wrap": crossing("wrap")}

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
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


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


def _native_setting(name: str, value: object) -> object:
    """The native value `w.name = value` stores, guarded as the constructor
    guards it. `none` restores a text or flag setting's default and clears
    `max_lines`, whose default is `None`; `width` and `tabsize` refuse it."""
    if name == "max_lines" and _is_absent(value):
        return None
    if name in _TEXTS:
        return a_text(value, "TextWrapper", name, cast("str", _DEFAULTS[name]))
    if name in _INTS:
        return an_int(value, "TextWrapper", name)
    return _unwrap_bool(value, bool(_DEFAULTS[name]))


def _setting(name: str) -> property:
    """One setting as an attribute, read and assigned as Python's is."""

    def read(self: TextWrapper) -> object:
        return to_poop(getattr(self._native, name))

    def write(self: TextWrapper, value: object) -> None:
        setattr(self._native, name, _native_setting(name, value))

    return property(read, write)


class TextWrapper(Object, name="TextWrapper"):
    """A text wrapper: `Textwrap.TextWrapper(width=40).fill(text)`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: textwrap.TextWrapper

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
        begun(self, textwrap.TextWrapper, _HOOKS)(**settings)

    def wrap(self, text: Str) -> List:
        lines = answer(past(self._native).wrap, a_str(text, "wrap"))
        return List(*(Str(line) for line in lines))

    def fill(self, text: Str) -> Str:
        return Str(answer(past(self._native).fill, a_str(text, "fill")))

    # The settings, as `textwrap.TextWrapper`'s attributes name them, read and
    # assigned as in Python.
    width = _setting("width")
    initial_indent = _setting("initial_indent")
    subsequent_indent = _setting("subsequent_indent")
    expand_tabs = _setting("expand_tabs")
    replace_whitespace = _setting("replace_whitespace")
    fix_sentence_endings = _setting("fix_sentence_endings")
    break_long_words = _setting("break_long_words")
    drop_whitespace = _setting("drop_whitespace")
    break_on_hyphens = _setting("break_on_hyphens")
    tabsize = _setting("tabsize")
    max_lines = _setting("max_lines")
    placeholder = _setting("placeholder")

    def __str__(self) -> str:
        # The settings that differ from Python's defaults, width always.
        shown = [f"width={self._native.width!r}"]
        for name, default in _DEFAULTS.items():
            value = getattr(self._native, name)
            if name != "width" and value != default:
                shown.append(f"{name}={value!r}")
        return f"{type(self).__name__}({', '.join(shown)})"

    def __repr__(self) -> str:
        return str(self)
