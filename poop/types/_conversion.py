"""What a program's class answers when it is asked for a native number or bytes.

`int(obj)`, `float(obj)`, `complex(obj)` and `bytes(obj)` ask the object, as do
`%`, `Math` and `Cmath`
(`doc/adr/0331-the-conversion-slots-join-the-adapted-protocol-slots.md`).
"""

import operator
from typing import TYPE_CHECKING, Any, cast

from poop.types._argument import a_real_or_exact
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
    hold one is a wrapper: that conversion is the caller's own.
    """
    cls = type(value)
    # A plain wrapper, which is almost every call, has nothing of a program's.
    if cls.__module__ != "__main__":
        return MISSING
    for slot in slots:
        holder = next((k for k in cls.__mro__ if slot in vars(k)), None)
        if holder is not None:
            return _ASKED[slot](value) if holder.__module__ == "__main__" else MISSING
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
