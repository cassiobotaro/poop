from itertools import starmap
from typing import TYPE_CHECKING, final

from poop.types._dict_view import _SetLikeView
from poop.types.boolean import to_boolean
from poop.types.dict_item_iterator import DictItemIterator
from poop.types.dict_reverse_item_iterator import DictReverseItemIterator
from poop.types.set import Set
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Iterator

    from poop.types.boolean import Boolean
    from poop.types.object import Object


@final
class DictItems(_SetLikeView[Tuple], name="dict_items"):
    """Live view over a Dict's items, mirroring Python's dict_items."""

    __slots__ = ()

    def __iter__(self) -> Iterator[Tuple]:
        return starmap(Tuple, self._dict._data.items())

    def iter(self) -> DictItemIterator:
        return DictItemIterator(self._dict._data.items())

    def reversed(self) -> DictReverseItemIterator:
        return DictReverseItemIterator(reversed(self._dict._data.items()))

    __reversed__ = reversed

    def includes(self, pair: Tuple) -> Boolean:
        # Delegate to __contains__ so a non-Tuple argument answers false the way
        # Python's `1 in d.items()` does, instead of reaching `pair._items` on a
        # non-Tuple and leaking the internal `_items` name through dispatch.
        return to_boolean(pair in self)

    def __contains__(self, item: object) -> bool:
        if not isinstance(item, Tuple) or len(item._items) != 2:
            return False
        k, v = item._items
        if k not in self._dict._data:
            return False
        held = self._dict._data[k]
        # Itself first, as CPython asks: a NaN is not equal to itself.
        return held is v or bool(held == v)

    def isdisjoint(self, other: object) -> Boolean:
        return self._isdisjoint(other)

    def _own(self) -> set[Object]:
        # Mirroring CPython, an operand's members are *not* required to be
        # 2-tuples: `dict.items() ^ {99}` keeps the 99, so non-pair elements
        # must survive `|`/`^` rather than be dropped. Only the *own* side is
        # built from pairs.
        return set(starmap(Tuple, self._dict._data.items()))

    def __xor__(self, other: object) -> Set:
        if not isinstance(other, DictItems):
            return super().__xor__(other)
        # Only the pairs one side has are hashed, as in CPython: two views
        # sharing an unhashable value still differ by the rest.
        return Set(
            *(pair for pair in self if pair not in other),
            *(pair for pair in other if pair not in self),
        )

    def _repr_items(self) -> str:
        return ", ".join(f"({k!r}, {v!r})" for k, v in self._dict._data.items())
