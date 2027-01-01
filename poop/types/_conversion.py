"""What a program's class answers when it is asked for a native number or bytes.

`int(obj)`, `float(obj)`, `complex(obj)` and `bytes(obj)` ask the object, as do
`%`, `Math` and `Cmath`
(`doc/adr/0331-the-conversion-slots-join-the-adapted-protocol-slots.md`).
"""

import decimal
import fractions
import operator
from typing import TYPE_CHECKING, Any, cast

from poop.types._argument import a_real_or_exact
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
lazy from poop.types.complex import Complex
lazy from poop.types.decimal_ import Decimal
lazy from poop.types.float import Float

if TYPE_CHECKING:
    from collections.abc import Callable

# How Python itself asks each slot.
_ASKED: dict[str, Callable[[Any], Any]] = {
    "__int__": int,
    "__float__": float,
    "__complex__": complex,
    "__index__": operator.index,
}


def slot_value(value: object, *slots: str) -> Any:  # noqa: ANN401 — a native of the slot's kind
    """The native `value` answers from the first of `slots` its class holds.

    `MISSING` when it holds none, and when the class nearest in the MRO to
    hold one is a wrapper: that conversion is the caller's own. A class that
    names `_converts` is asked as a program's is: `Unittest.mock`'s are.
    """
    cls = type(value)
    # A plain wrapper, which is almost every call, has nothing of a program's.
    if cls.__module__ != "__main__" and not hasattr(cls, "_converts"):
        return MISSING
    for slot in slots:
        holder = next((k for k in cls.__mro__ if slot in vars(k)), None)
        if holder is not None:
            asked = holder.__module__ == "__main__" or "_converts" in vars(holder)
            return _ASKED[slot](value) if asked else MISSING
    return MISSING


def asked_for_bytes(value: object) -> Any:  # noqa: ANN401 — `bytes`, or `MISSING`
    """The bytes an object says it stands for, or `MISSING` for one that does not.

    A program's class with a `__bytes__`, or a mirror whose Python twin has one:
    a message of `email` is its text, and a path its name.
    """
    return bytes(cast("Any", value)) if hasattr(type(value), "__bytes__") else MISSING


def a_double(value: object, selector: str) -> Any:  # noqa: ANN401 — a native real
    """`value` where a C function takes a `double`, or POOP's refusal.

    A `float` is read as it is, its class's `__float__` never asked: `math`
    reads one so, where `float(x)` asks.
    """
    if not isinstance(value, Float):
        own = slot_value(value, "__float__", "__index__")
        if own is not MISSING:
            return own
    return a_real_or_exact(value, selector)


def a_c_complex(value: object, selector: str) -> Any:  # noqa: ANN401 — a native number
    """`value` where a C function takes a `complex`, or POOP's refusal.

    A `complex` is read as it is. A `float` and a `Decimal` are asked for
    their `__complex__` alone, and anything else for its `__float__` next.
    """
    if isinstance(value, Complex):
        return a_real_or_exact(value, selector, real=False)
    own = slot_value(value, "__complex__")
    if own is not MISSING:
        return own
    if not isinstance(value, (Float, Decimal)):
        own = slot_value(value, "__float__", "__index__")
        if own is not MISSING:
            return own
    return a_real_or_exact(value, selector, real=False)


def real_of(value: object) -> Any:  # noqa: ANN401 — a native real, or `MISSING`
    """The native of any kind of real number, or `MISSING` for a value that is none.

    An `int`, a `float`, a `Decimal`, a `Fraction`, or what a program's class
    answers for its `__float__` or `__index__`. A `Decimal` stays one, for the
    function to use or to refuse as Python's does
    (`doc/adr/0340-an-argument-takes-every-kind-python-takes.md`). A `bool` is
    not among them: whoever takes one says so.
    """
    if not isinstance(value, Float):
        own = slot_value(value, "__float__", "__index__")
        if own is not MISSING:
            return own
    raw = _faithful(value)
    if isinstance(raw, int | float | decimal.Decimal | fractions.Fraction):
        return MISSING if isinstance(raw, bool) else raw
    return MISSING


def seconds_of(value: object) -> Any:  # noqa: ANN401 — an `int` or a `float`, or `MISSING`
    """`real_of` for a wait or a moment, which is read as a `float`.

    Python reads some in C, which takes any real number, and adds others to
    the clock's `float`, which a `Decimal` refuses to join. POOP reads all of
    them the first way.
    """
    raw = real_of(value)
    if isinstance(raw, decimal.Decimal | fractions.Fraction):
        return float(raw)
    return raw


def whole_of(value: object) -> Any:  # noqa: ANN401 — an `int`, or `MISSING`
    """The native `int` of any value Python takes for one, or `MISSING`.

    An `int`, or what a program's class answers for its `__index__`. A `bool`
    is not among them, as for `real_of`.
    """
    own = slot_value(value, "__index__")
    if own is not MISSING:
        return own
    raw = _faithful(value)
    return raw if isinstance(raw, int) and not isinstance(raw, bool) else MISSING
