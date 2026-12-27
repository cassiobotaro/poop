"""`ChainMap`, injected under its own name from Python's `collections`.

A view over the mappings it is built from, held in `maps`, a `list` the
program can change, as Python's is. The read side is `_MappingMixin`'s, over a
native `collections.ChainMap` of the mappings' payloads built on each read, so
a change to any of them shows at once; the writes reach the first mapping
only, as Python's do.
"""

import collections
from collections.abc import Iterable
from reprlib import recursive_repr
from typing import TYPE_CHECKING, Any, ClassVar, Self, cast, override

from poop.types import mirrors
from poop.types._at import no_key
from poop.types._mapping import _MappingMixin, compared, given
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.dict import Dict
from poop.types.list import List
from poop.types.mapping_proxy import _mapping_data, entries_of
from poop.types.none import none
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import MutableMapping

    from poop.types.none import NoneClass
    from poop.types.object import Object


def _a_mapping(value: object) -> _MappingMixin:
    if isinstance(value, _MappingMixin):
        return value
    raise mirrors.TypeError(
        f"ChainMap expects mappings, got {article(type(value).__name__)}"
    )


class _Reading(collections.ChainMap[Any, Any]):
    """The mappings' entries, each value read through the program's object.

    Python's `values`, `items` and `get` send the object its own
    `__getitem__`, and that asks each mapping for its.
    """

    reader: ChainMap

    def __getitem__(self, key: Object) -> Object:
        return self.reader[key]


class ChainMap(_MappingMixin, name="ChainMap"):
    __slots__ = ("_maps",)

    _kept_on_the_object: ClassVar[frozenset[str]] = frozenset({"maps"})
    __hash__ = None
    _reflects_or: ClassVar[bool] = True
    _walks_its_own_way: ClassVar[bool] = True

    def __init__(self, *maps: Object) -> None:
        self._maps = List(*(_a_mapping(m) for m in maps)) if maps else List(Dict())

    def __copy__(self) -> Self:
        # The first mapping is what a chain writes to; the rest stay shared.
        first, *rest = self._maps._items
        return type(self)(_a_mapping(first).copy(), *rest)

    @property
    def maps(self) -> List:
        """An attribute, as Python's is: `cm.maps`, the live list."""
        return self._maps

    @property
    def _data(self) -> collections.ChainMap[Object, Object]:  # ty: ignore[incompatible-property-override] — the mixin reads it as a mapping
        data = _Reading(*(_a_mapping(m)._data for m in self._maps))
        data.reader = self
        return data

    @override
    def _read(self, key: Object) -> Object:
        # Each mapping asked in turn by its own reading, as Python's does, so
        # one with a `__missing__` or a factory answers for a key it lacks.
        for mapping in self._maps:
            try:
                return _a_mapping(mapping)[key]
            except KeyError:
                continue
        return self.__missing__(key)

    def _first(self) -> MutableMapping[Object, Object]:
        return self._writable()._data

    def _writable(self) -> Dict | ChainMap:
        if not len(self._maps):
            raise mirrors.KeyError("ChainMap has no mapping to write to")
        first = _a_mapping(self._maps._items[0])
        if not isinstance(first, (Dict, ChainMap)):
            raise mirrors.TypeError(
                f"ChainMap's first mapping is {article(type(first).__name__)}, "
                "which cannot change"
            )
        return first

    @classmethod
    def _wrapping(cls, data: dict[Object, Object]) -> Self:
        return cls(Dict._wrapping(data))

    def at_put(self, key: Object, val: Object) -> Self:
        self._writable().at_put(key, val)
        return self

    def setdefault(self, key: Object, default: Object = none) -> Object:
        # Read through every mapping, written to the first, as Python's is.
        try:
            return self[key]
        except KeyError as exc:
            reraise_programs_own(exc)
        self.at_put(key, default)
        return default

    def update(
        self, other: Object | NoneClass | None = None, /, **pairs: Object
    ) -> NoneClass:
        for key, value in given(other, pairs, "update"):
            self.at_put(key, value)
        return none

    def pop(self, key: Object, default: object = MISSING) -> Object:
        first = self._first()
        if key in first:
            return first.pop(key)
        if default is MISSING:
            raise no_key(self, key)
        return cast("Object", default)

    def popitem(self) -> Tuple:
        try:
            k, v = self._first().popitem()
        except KeyError as exc:
            reraise_programs_own(exc)
            raise mirrors.KeyError(
                "ChainMap has no element to remove — its first mapping is empty"
            ) from None
        return Tuple(k, v)

    def clear(self) -> NoneClass:
        self._first().clear()
        return none

    def copy(self) -> Self:
        return ChainMap.__copy__(self)

    def new_child(self, m: Object | NoneClass | None = None, **pairs: Object) -> Self:
        # Python's own order: the keywords become the child, or update the
        # mapping handed in.
        child = Dict() if _is_absent(m) else _a_mapping(m)
        if pairs:
            if not isinstance(child, Dict):
                raise mirrors.TypeError(
                    f"#new_child cannot add keywords to "
                    f"{article(type(child).__name__)}, which cannot change"
                )
            child.update(**pairs)
        return type(self)(child, *self._maps._items)

    @property
    def parents(self) -> Self:
        """An attribute, as Python's is: every mapping but the first."""
        return type(self)(*self._maps._items[1:])

    def __or__(self, other: object) -> Self:
        other_data = _mapping_data(other)
        if other_data is None:
            return NotImplemented
        fresh = self.copy()
        fresh._first().update(other_data)
        return fresh

    def __ror__(self, other: object) -> Self:
        other_data = _mapping_data(other)
        if other_data is None:
            return NotImplemented
        merged = dict(other_data)
        for mapping in reversed(self._maps._items):
            merged.update(_a_mapping(mapping)._data)
        return type(self)(Dict._wrapping(merged))

    def __ior__(self, other: object) -> Self:
        # Python's updates the first mapping with whatever `update` takes.
        if entries_of(other) is None and not isinstance(other, Iterable):
            return NotImplemented
        self._writable().update(cast("Object", other))
        return self

    @override
    def _entries(self) -> object:
        return compared(self, super()._entries())

    @recursive_repr(fillvalue="...")
    def __str__(self) -> str:
        return f"{type(self).__name__}({', '.join(repr(m) for m in self._maps)})"
