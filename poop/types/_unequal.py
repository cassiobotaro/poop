"""What `==` answers for an operand the receiver's class knows nothing of.

Python's `__eq__` answers `NotImplemented` there, and the interpreter then asks
the other operand's. POOP's answered `false`, which is final: `1 == q` never
reached the `__eq__` a program wrote for `q`, though `q == 1` did, and
`includes`, `index`, `count` and a key lookup missed it the same way
(`doc/adr/0296-an-equality-that-does-not-know-the-other-operand-asks-it.md`).
"""

from typing import TYPE_CHECKING, cast

lazy from poop.types.boolean import false

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean

# On an `__eq__` a decorator generated for a program's class: it compares two
# instances of that class and declines every other operand, so there is
# nothing to ask it.
_GENERATED = "_poop_generated"


def generated[F: Callable[..., object]](method: F) -> F:
    """`method`, a generated `__eq__`, marked as one that needs no asking."""
    setattr(method, _GENERATED, True)
    return method


def written_by_program(value: object, slot: str) -> bool:
    """Whether `value`'s class answers `slot` with a method a program wrote.

    `PoopMeta` files a program's class under `__main__` (ADR 83), and the first
    class in the MRO to hold the slot is the one Python calls.
    """
    for klass in type(value).__mro__:
        entry = vars(klass).get(slot)
        if entry is not None:
            return klass.__module__ == "__main__" and not hasattr(entry, _GENERATED)
    return False  # pragma: no cover — `object`, last in every MRO, holds both slots


def programs_own(cls: type, name: str) -> bool:
    """Whether the first class in `cls`'s MRO to hold `name` is the program's."""
    for klass in cls.__mro__:
        if name in vars(klass):
            return klass.__module__ == "__main__"
    return False


def overrides(value: object, name: str) -> bool:
    """Whether `value` answers `name` in the program's words, right now.

    What a program sets on the object stands in front of its class, as in
    Python: `parser.error = lambda message: …`.
    """
    return name in getattr(value, "__dict__", ()) or programs_own(type(value), name)


def unequal(other: object) -> Boolean:
    """`false`, or `NotImplemented` where `other` wrote an `__eq__` to ask.

    Never `NotImplemented` for an operand with none: Python would then fall
    back to a raw `bool`, which answers no message.
    """
    if written_by_program(other, "__eq__") or getattr(type(other), "_compares", False):
        return cast("Boolean", NotImplemented)
    return false


def settled(other: object) -> Boolean:
    """`unequal`, for a receiver whose own class `_compares`.

    Two such that asked each other back would both decline, and Python would
    answer a raw `bool`. So one asks only what may equal anything: a program's
    object, `Unittest.mock.ANY` and a `MagicMock`.
    """
    if written_by_program(other, "__eq__") or getattr(
        type(other), "_may_equal_any", False
    ):
        return cast("Boolean", NotImplemented)
    return false
