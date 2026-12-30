"""A value for a Python function that writes its `str`.

`csv`, `configparser`, `urlencode` and `logging` write a value that is no text
as `str` has it. Crossed to Python's own, a `Counter`, a named tuple, an enum's
member or an object with a `__str__` would write what it wraps instead.
"""

from numbers import Number
from typing import Any, cast

from poop.types._bridge import _to_poop, to_python
lazy from poop.types.boolean import Boolean
lazy from poop.types.float import Float
lazy from poop.types.int import Int
lazy from poop.types.none import NoneClass
lazy from poop.types.string import Str


class Shown:
    """A POOP value that writes itself as `text`, and is read back as itself."""

    __slots__ = ("poop", "text")

    def __init__(self, poop: object, text: str) -> None:
        self.poop = poop
        self.text = text

    def __str__(self) -> str:
        return self.text

    def __repr__(self) -> str:
        return repr(self.poop)


class ShownNumber(Shown):
    """A number that writes itself so: `csv` puts no quotes around one."""

    __slots__ = ()

    def __float__(self) -> float:
        return float(cast("Any", to_python(self.poop)))


for _kind in (Shown, ShownNumber):
    _to_poop.register(_kind, lambda value: value.poop)


def shown(value: object, *, keep_text: bool = False) -> object:
    """`value` as Python's own, or a `Shown` where that would write another text.

    `keep_text` is for a function that writes a `str` as it is and asks only
    what is no text for its `str`, as `csv` does.
    """
    if type(value) in {Str, Int, Float, Boolean, NoneClass}:
        return to_python(value)
    native = to_python(value)
    if native is value or (keep_text and isinstance(native, str)):
        return native
    text = str(value)
    if text == str(native):
        return native
    return (ShownNumber if isinstance(native, Number) else Shown)(value, text)
