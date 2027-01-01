import weakref
from typing import TYPE_CHECKING, Any, Self

from poop.types._unwrap import _is_absent
from poop.types.object import Object

if TYPE_CHECKING:
    from poop.types.none import NoneClass
    from poop.types.string import Str

# The one that stands for each of Python's, by the `id` of the one it keeps:
# a marker handed to Python and answered back, as `argparse` does with a
# `default`, is the program's own.
_HELD: weakref.WeakValueDictionary[int, Sentinel] = weakref.WeakValueDictionary()


class Sentinel(Object, name="sentinel"):
    """Python 3.15's `sentinel` (PEP 661): a unique marker that prints as its name.

    What CPython answers, and so what this does: every `sentinel("MISSING")`
    is a *new* object — two calls with one name are not identical and do not
    compare equal — whose `repr` is the name, or the `repr` keyword when one
    is given; it is truthy, hashes by identity, and answers no message of its
    own beyond `Object`'s, so `x.is_identical(MISSING)` is the question it
    exists for. A copy of one is itself, so a marker inside what was copied is
    still found. The `|` that builds a type union (`int | MISSING`) belongs to
    annotations, which POOP does not write, so `Sentinel` declines `|` like any
    other operand.
    """

    __slots__ = ("__weakref__", "_name", "_native", "_repr")

    def __init__(self, name: Str, repr_: Str | NoneClass | None = None) -> None:
        self._name = name
        self._repr = name if _is_absent(repr_) else repr_
        self._native = sentinel(str(name), repr=str(self._repr))
        _HELD[id(self._native)] = self

    @classmethod
    def _of(cls, native: sentinel, name: Str, repr_: Str) -> Sentinel:
        """The one that stands for `native`, which the program may hold already."""
        if (held := _HELD.get(id(native))) is not None:
            return held
        made = object.__new__(cls)
        made._name, made._repr, made._native = name, repr_, native
        return _HELD.setdefault(id(native), made)

    def __str__(self) -> str:
        return str(self._repr)

    def __copy__(self) -> Self:
        return self

    def __deepcopy__(self, memo: dict[int, Any]) -> Self:
        return self
