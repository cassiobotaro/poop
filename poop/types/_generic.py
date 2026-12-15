"""`specialized`: a generic class read with its type arguments (ADR 283).

`Box[int](3)` and `class IntStack(Stack[int])` are Python's notation for a
generic class and its type arguments. A program's values are read with `at`,
so a subscript on one, `bases[0]`, is refused here with `no_subscript`'s own
sentence rather than CPython's `'list' object is not subscriptable`.
"""

from poop.types import mirrors
from poop.types.object import Object
from poop.types.tuple import Tuple

SUBSCRIPT_REFUSAL = "subscript obj[key] is forbidden — use obj.at(key) instead"


def specialized(target: object, arguments: object) -> object:
    """`target[arguments]`, for a class or a `typing` form, never a value."""
    if isinstance(target, Object):
        raise mirrors.TypeError(SUBSCRIPT_REFUSAL)
    # `Pair[str, int]` reaches here with its arguments built as a POOP tuple;
    # `typing` counts them only in its own.
    if isinstance(arguments, Tuple):
        arguments = tuple(arguments._items)
    return target[arguments]  # ty: ignore[not-subscriptable]
