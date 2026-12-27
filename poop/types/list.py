import builtins
from collections.abc import Iterable
from reprlib import recursive_repr
from typing import TYPE_CHECKING, ClassVar, Self

from poop.types._argument import Key, a_collection, an_int
from poop.types._at import (
    at_index,
    indexing,
    no_element_at,
    no_element_equal_to,
    nothing_to_remove,
)
from poop.types._iterable_mixin import _IterableMixin, _sorting
from poop.types._ordered import _OrderedMixin
from poop.types._raised import reraise_programs_own
from poop.types._reflected import reflected
from poop.types._repeat import _repeat_count
from poop.types._sentinel import NOT_A_COUNT
from poop.types._sequence import _SequenceMixin
from poop.types._unwrap import _is_absent
from poop.types._value_eq import _ValueEqMixin
from poop.types.boolean import false, to_boolean
from poop.types.int import Int
from poop.types.list_iterator import ListIterator
from poop.types.none import none
from poop.types.object import Object
from poop.types.slice import Slice, _resolve_py_slice

if TYPE_CHECKING:
    from poop.types._index import Index
    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.string import Str


class List(
    _SequenceMixin,
    _OrderedMixin,
    _ValueEqMixin,
    _IterableMixin[Object],
    Object,
    name="list",
):
    __slots__ = ("_items",)
    _items: list[Object]
    _eq_attr: ClassVar[str] = "_items"
    _eq_group: ClassVar[str | None] = "list"
    _order_group: ClassVar[str | None] = "list"
    __hash__ = None

    def _rewrap(self, raw: Iterable[Object]) -> List:
        return List(*raw)

    def __init__(self, *elements: Object) -> None:
        self._items: list[Object] = list(elements)

    def len(self) -> Int:
        return Int(len(self._items))

    def at(self, index: Index) -> Object:
        return at_index(self._items, index, self)

    def at_put(self, index: Index, obj: Object) -> List:
        """Replace the element at `index` — the write half of `at`.

        `no_subscript` refuses `xs[0] = 9` and names this as the substitute.
        `at` reads, `Dict.at_put` and `ByteArray.at_put` write, and the one
        collection between them that is indexable, mutable and ordered needs a
        way to replace an element too: `xs.pop(i)` followed by
        `xs.insert(i, v)` is two messages for one assignment, and the list is
        short an element in between.

        Mirrors `ByteArray.at_put` down to the refusals, both of which are
        reachable from the same slip — a bad position, and a position that is
        not one.
        """
        with indexing(self, self._items, index, "at_put"):
            self._items[index] = obj
        return self

    def slice(
        self,
        start_or_slice: Index | Slice | NoneClass | None,
        stop: Index | NoneClass | None = None,
        step: Index | NoneClass | None = None,
    ) -> List:
        py = _resolve_py_slice(start_or_slice, stop, step)
        return List(*self._items[py])

    def __add__(self, other: object) -> List:
        if not isinstance(other, List):
            return NotImplemented  # foreign operand -> faithful TypeError
        return List(*self._items + other._items)

    def __iadd__(self, other: Iterable[Object]) -> Self:
        answer = reflected(other, "__radd__", self)
        if answer is not NotImplemented:
            return answer
        # Declined rather than guarded: `xs += 5` is an operator, and its
        # refusal is the one `xs + 5` already gives.
        if not isinstance(other, Iterable):
            return NotImplemented
        self._items.extend(list(other) if other is self else other)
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

    def iter(self) -> ListIterator:
        return ListIterator(self._items)

    def includes(self, obj: Object) -> Boolean:
        return to_boolean(obj in self)

    def reversed(self) -> List:
        return List(*builtins.reversed(self._items))

    def append(self, obj: Object) -> NoneClass:
        self._items.append(obj)
        return none

    def pop(self, index: Index | NoneClass | None = None) -> Object:
        try:
            if _is_absent(index):
                return self._items.pop()
            return self._items.pop(an_int(index, "pop", "index"))
        except IndexError as exc:
            # `pop index out of range` / `pop from empty list` — the method
            # named as a Python call, and no receiver in either sentence.
            reraise_programs_own(exc)
            if _is_absent(index):
                raise nothing_to_remove(self, "IndexError") from None
            raise no_element_at(self, self._items, index) from None

    def clear(self) -> NoneClass:
        self._items.clear()
        return none

    def copy(self) -> List:
        return List(*self._items)

    def count(self, obj: Object) -> Int:
        return Int(self._items.count(obj))

    def extend(self, other: Iterable[Object]) -> NoneClass:
        # Of itself, what it held when asked, as Python reads one.
        given = a_collection(other, "extend")
        self._items.extend(list(given) if given is self else given)
        return none

    def index(
        self,
        obj: Object,
        start: Index | NoneClass | None = None,
        stop: Index | NoneClass | None = None,
    ) -> Int:
        return self._index_of(obj, start, stop)

    def insert(self, i: Index, obj: Object) -> NoneClass:
        self._items.insert(an_int(i, "insert", "index"), obj)
        return none

    def remove(self, obj: Object) -> NoneClass:
        try:
            self._items.remove(obj)
        except ValueError as exc:
            reraise_programs_own(exc)
            raise no_element_equal_to(self, obj) from None
        return none

    def reverse(self) -> NoneClass:
        self._items.reverse()
        return none

    def sort(
        self,
        *,
        key: Key[Object] = None,
        reverse: Boolean = false,
    ) -> NoneClass:
        # Keyword-only, mirroring `list.sort(*, key, reverse)`. See `sorted`.
        # The native sort, which empties the list while the blocks run and so
        # refuses a key that changes it.
        self._items.sort(**_sorting(key, reverse, "sort"))
        return none

    def print(
        self,
        *,
        sep: Str | NoneClass | None = None,
        end: Str | NoneClass | None = None,
        file: object = None,
        flush: Boolean | NoneClass | None = None,
    ) -> NoneClass:
        return self._print_items(sep, end, flush, file)

    # A list can hold itself, and printing one unguarded recurses until the
    # stack gives out — a `RecursionError` about POOP's own internals, raised by a
    # program that only asked to see its data. CPython prints the ellipsis
    # every container prints for a cycle; `recursive_repr` is how it is spelled
    # for a Python-level `__repr__`, and the fill value is the one `list` uses.
    @recursive_repr(fillvalue="[...]")
    def __str__(self) -> str:
        return f"[{', '.join(repr(item) for item in self._items)}]"
