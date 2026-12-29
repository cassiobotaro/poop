import operator
from typing import TYPE_CHECKING, ClassVar, Self

from poop.types._at import no_element_equal_to, nothing_to_remove
from poop.types._iterable_mixin import _IterableMixin
from poop.types._raised import reraise_programs_own
from poop.types._set_algebra import (
    _elements,
    _other_set,
    _SetAlgebraMixin,
    probed,
    shown_once,
)
from poop.types._value_eq import _ValueEqMixin
from poop.types.boolean import to_boolean
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.set_iterator import SetIterator

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from collections.abc import Set as AbstractSet

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass


class Set(_SetAlgebraMixin, _ValueEqMixin, _IterableMixin[Object], Object, name="set"):
    __slots__ = (
        "__weakref__",
        "_data",
    )
    _data: set[Object]
    _eq_attr: ClassVar[str] = "_data"
    _eq_group: ClassVar[str | None] = "set"
    __hash__ = None

    def __init__(self, *elements: Object) -> None:
        self._data: set[Object] = set(elements)

    def add(self, obj: Object) -> NoneClass:
        self._data.add(obj)
        return none

    def remove(self, obj: Object) -> NoneClass:
        # `discard` is the spelling that asks; `remove` asserts, so only this
        # one can fail. CPython answers the element's bare repr.
        try:
            self._data.remove(probed(obj))
        except KeyError as exc:
            reraise_programs_own(exc)
            raise no_element_equal_to(self, obj, "KeyError") from None
        return none

    def discard(self, obj: Object) -> NoneClass:
        self._data.discard(probed(obj))
        return none

    def clear(self) -> NoneClass:
        self._data.clear()
        return none

    def copy(self) -> Set:
        return Set(*self._data)

    def pop(self) -> Object:
        try:
            return self._data.pop()
        except KeyError as exc:
            reraise_programs_own(exc)
            raise nothing_to_remove(self) from None

    def union(self, *others: Object) -> Set:
        return self._combined("union", others)

    def intersection(self, *others: Object) -> Set:
        return self._combined("intersection", others)

    def difference(self, *others: Object) -> Set:
        return self._combined("difference", others)

    def symmetric_difference(self, other: Object) -> Set:
        return self._combined("symmetric_difference", (other,))

    def update(self, *others: Object) -> NoneClass:
        self._data.update(*(_elements(o, "update") for o in others))
        return none

    def intersection_update(self, *others: Object) -> NoneClass:
        self._data.intersection_update(
            *(_elements(o, "intersection_update") for o in others)
        )
        return none

    def difference_update(self, *others: Object) -> NoneClass:
        self._data.difference_update(
            # Of itself, what it held when asked, as Python reads one.
            *(
                set(self._data) if o is self else _elements(o, "difference_update")
                for o in others
            )
        )
        return none

    def symmetric_difference_update(self, other: Object) -> NoneClass:
        self._data.symmetric_difference_update(
            _elements(other, "symmetric_difference_update")
        )
        return none

    def isdisjoint(self, other: Object) -> Boolean:
        return self._asks("isdisjoint", other)

    def issubset(self, other: Object) -> Boolean:
        return self._asks("issubset", other)

    def issuperset(self, other: Object) -> Boolean:
        return self._asks("issuperset", other)

    def includes(self, obj: Object) -> Boolean:
        return to_boolean(obj in self)

    def len(self) -> Int:
        return Int(len(self._data))

    def _rewrap(self, raw: Iterable[Object]) -> Set:
        return Set(*raw)

    def iter(self) -> SetIterator:
        return SetIterator(self._data)

    def _inplace(
        self, other: object, op: Callable[[set[Object], AbstractSet[Object]], object]
    ) -> Self:
        raw = _other_set(other)
        if raw is None:
            return NotImplemented
        op(self._data, raw)
        return self

    # In-place set operators mutate the receiver (CPython ``s |= other`` keeps
    # ``s``'s identity, so aliases observe the change). Without these, augmented
    # assignment would fall back to the binary ``__or__``/... from
    # _SetAlgebraMixin, rebind the name to a fresh Set, and silently leave any
    # alias pointing at the unchanged original.
    def __ior__(self, other: object) -> Self:
        return self._inplace(other, operator.ior)

    def __iand__(self, other: object) -> Self:
        return self._inplace(other, operator.iand)

    def __isub__(self, other: object) -> Self:
        return self._inplace(other, operator.isub)

    def __ixor__(self, other: object) -> Self:
        return self._inplace(other, operator.ixor)

    @shown_once
    def __str__(self) -> str:
        if not self._data:
            return f"{type(self).__name__}()"
        shown = "{" + ", ".join(repr(item) for item in self._data) + "}"
        # Python writes a subclass's name, and none for a `set`.
        return shown if type(self) is Set else f"{type(self).__name__}({shown})"
