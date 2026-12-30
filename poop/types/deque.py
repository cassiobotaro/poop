"""`deque`, injected under its own name from Python's `collections`.

A sequence over a native `collections.deque` of POOP elements, so both ends,
`rotate` and the bound `maxlen` sets are CPython's own. It shares `List`'s
mixins: `len`, iteration, `in`, `*`, `index`, ordering and equality by value
read the payload the same way, and a deque compares only with a deque, as in
Python.
"""

import collections
from collections.abc import Iterable
from reprlib import recursive_repr
from typing import TYPE_CHECKING, ClassVar, Self, final

from poop.types import mirrors
from poop.types._argument import a_collection, an_int
from poop.types._at import at_index, indexing, no_element_equal_to, nothing_to_remove
from poop.types._iterable_mixin import _IterableMixin
from poop.types._iterator_base import _IteratorBase
from poop.types._ordered import _OrderedMixin
from poop.types._raised import reraise_programs_own
from poop.types._reflected import reflected
from poop.types._repeat import _repeat_count
from poop.types._sentinel import NOT_A_COUNT
from poop.types._sequence import _SequenceMixin
from poop.types._unwrap import _is_absent
from poop.types._value_eq import _ValueEqMixin
from poop.types._value_first import _ValueFirst
from poop.types.boolean import to_boolean
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object

if TYPE_CHECKING:
    from poop.types._index import Index
    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.string import Str


@final
class DequeIterator(_IteratorBase[Object], name="deque_iterator", iterating="deque"):
    __slots__ = ()


def _a_maxlen(value: object) -> int | None:
    if _is_absent(value):
        return None
    bound = an_int(value, "deque", "maxlen")
    if bound < 0:
        raise mirrors.ValueError("deque's maxlen must not be negative")
    return bound


class Deque(
    _SequenceMixin,
    _OrderedMixin,
    _ValueEqMixin,
    _IterableMixin[Object],
    _ValueFirst,
    Object,
    name="deque",
):
    __slots__ = (
        "__weakref__",
        "_items",
    )
    _items: collections.deque[Object]  # ty: ignore[incompatible-attribute-override] — the mixins only walk, measure and index it
    _made_from_arguments: ClassVar[bool] = False
    _eq_attr: ClassVar[str] = "_items"
    _eq_group: ClassVar[str | None] = "deque"
    _order_group: ClassVar[str | None] = "deque"
    __hash__ = None

    def __init__(
        self,
        iterable: Object | NoneClass | None = None,
        maxlen: Int | NoneClass | None = None,
    ) -> None:
        elements = () if _is_absent(iterable) else a_collection(iterable, "deque")
        self._items = collections.deque(elements, _a_maxlen(maxlen))

    def _rewrap(self, raw: Iterable[Object]) -> Self:
        fresh = self._copied()
        fresh._items = collections.deque(raw, self._items.maxlen)
        return fresh

    @property
    def maxlen(self) -> Int | NoneClass:
        """An attribute, read-only as Python's is: `d.maxlen`."""
        bound = self._items.maxlen
        return none if bound is None else Int(bound)

    def len(self) -> Int:
        return Int(len(self._items))

    def at(self, index: Index) -> Object:
        return at_index(self._items, index, self)

    def at_put(self, index: Index, obj: Object) -> Self:
        with indexing(self, self._items, index, "at_put"):
            self._items[index] = obj
        return self

    def iter(self) -> DequeIterator:
        return DequeIterator(self._items)

    def includes(self, obj: Object) -> Boolean:
        return to_boolean(obj in self._items)

    def reversed(self) -> Self:
        return self._rewrap(reversed(self._items))

    def append(self, obj: Object) -> NoneClass:
        self._items.append(obj)
        return none

    def appendleft(self, obj: Object) -> NoneClass:
        self._items.appendleft(obj)
        return none

    def extend(self, other: Object) -> NoneClass:
        self._items.extend(self._given(other, "extend"))
        return none

    def extendleft(self, other: Object) -> NoneClass:
        self._items.extendleft(self._given(other, "extendleft"))
        return none

    def _given(self, other: object, selector: str) -> Iterable[Object]:
        """What `other` holds: of itself, what it held when asked."""
        given = a_collection(other, selector)
        return list(given) if given is self else given

    def pop(self) -> Object:
        try:
            return self._items.pop()
        except IndexError as exc:
            reraise_programs_own(exc)
            raise nothing_to_remove(self, "IndexError") from None

    def popleft(self) -> Object:
        try:
            return self._items.popleft()
        except IndexError as exc:
            reraise_programs_own(exc)
            raise nothing_to_remove(self, "IndexError") from None

    def rotate(self, n: Int | NoneClass | None = None) -> NoneClass:
        self._items.rotate(an_int(n, "rotate", "n", 1))
        return none

    def insert(self, i: Index, obj: Object) -> NoneClass:
        try:
            self._items.insert(an_int(i, "insert", "index"), obj)
        except IndexError as exc:
            reraise_programs_own(exc)
            raise mirrors.IndexError(
                f"deque is full — it holds its maxlen of {self._items.maxlen}"
            ) from None
        return none

    def remove(self, obj: Object) -> NoneClass:
        try:
            self._items.remove(obj)
        except ValueError as exc:
            reraise_programs_own(exc)
            raise no_element_equal_to(self, obj) from None
        return none

    def clear(self) -> NoneClass:
        self._items.clear()
        return none

    def copy(self) -> Self:
        return self._copied()

    def _copied(self) -> Self:
        # Apart from `copy`, which a program may write over: Python's `d + e`
        # and `d * n` make their deque without sending it.
        #
        # The class called with this deque, as Python calls it, so an
        # `__init__` that asks for the elements is handed them.
        bound = self._items.maxlen
        return type(self)(self) if bound is None else type(self)(self, Int(bound))

    def count(self, obj: Object) -> Int:
        return Int(self._items.count(obj))

    def index(
        self,
        obj: Object,
        start: Index | NoneClass | None = None,
        stop: Index | NoneClass | None = None,
    ) -> Int:
        return self._index_of(obj, start, stop)

    def reverse(self) -> NoneClass:
        self._items.reverse()
        return none

    def __add__(self, other: object) -> Self:
        if not isinstance(other, Deque):
            return NotImplemented
        joined = self._copied()
        joined._items.extend(other._items)
        return joined

    def __iadd__(self, other: object) -> Self:
        answer = reflected(other, "__radd__", self)
        if answer is not NotImplemented:
            return answer
        # Any collection, as `extend` takes and as Python's `+=` does; `+`
        # takes another `deque` alone (ADR 305).
        if not isinstance(other, Iterable):
            return NotImplemented
        self._items.extend(other._items if isinstance(other, Deque) else other)
        return self

    def __imul__(self, other: object) -> Self:
        answer = reflected(other, "__rmul__", self)
        if answer is not NotImplemented:
            return answer
        count = _repeat_count(other)
        if count is NOT_A_COUNT:
            return NotImplemented
        self._items *= count
        return self

    def print(
        self,
        *,
        sep: Str | NoneClass | None = None,
        end: Str | NoneClass | None = None,
        file: object = None,
        flush: Boolean | NoneClass | None = None,
    ) -> NoneClass:
        return self._print_items(sep, end, flush, file)

    @recursive_repr(fillvalue="[...]")
    def __str__(self) -> str:
        items = ", ".join(repr(item) for item in self._items)
        bound = self._items.maxlen
        if bound is None:
            return f"{type(self).__name__}([{items}])"
        return f"{type(self).__name__}([{items}], maxlen={bound})"
