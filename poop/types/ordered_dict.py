"""`OrderedDict`, injected under its own name from Python's `collections`.

A `Dict` whose payload is a native `collections.OrderedDict`, so the order
messages (`move_to_end`, `popitem(last=...)`) and the order-sensitive equality
between two of them are CPython's own: `_MappingMixin.__eq__` compares the
payloads, and an `OrderedDict` payload compares by order only against another
(`doc/adr/0113-collections-is-injected-as-the-names-a-program-imports-from-it.md`).
"""

import collections
from reprlib import recursive_repr
from typing import TYPE_CHECKING, ClassVar, Self, cast

from poop.types._at import no_key, nothing_to_remove
from poop.types._mapping import given, stores
from poop.types._raised import reraise_programs_own
from poop.types._unequal import programs_own
from poop.types._unwrap import _unwrap_bool
from poop.types._value_first import _ValueFirst
from poop.types.dict import Dict
from poop.types.mapping_proxy import _mapping_data, _read_by_key, merge_operand
from poop.types.none import none
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.object import Object


class OrderedDict(_ValueFirst, Dict, name="OrderedDict"):
    __slots__ = ("__weakref__",)
    _made_from_arguments: ClassVar[bool] = False
    _walks_its_own_way: ClassVar[bool] = True

    def __init__(
        self, other: Object | NoneClass | None = None, /, **pairs: Object
    ) -> None:
        self._data = collections.OrderedDict()
        self._take_in(other, pairs)

    @classmethod
    def _wrapping(cls, data: dict[Object, Object]) -> Self:
        wrapped = cls()
        wrapped._data = (
            data
            if isinstance(data, collections.OrderedDict)
            else collections.OrderedDict(data)
        )
        return wrapped

    def _native(self) -> collections.OrderedDict[Object, Object]:
        return cast("collections.OrderedDict[Object, Object]", self._data)

    def copy(self) -> Self:
        if stores(type(self)) or programs_own(type(self), "at"):
            made = type(self)()
            for key in self:
                made.at_put(key, self.at(key))
            return made
        return type(self)._wrapping(self._data.copy())

    def setdefault(self, key: Object, default: Object = none) -> Object:
        if key in self._data:
            return self.at(key)
        self.at_put(key, default)
        return default

    def _take_in(
        self, other: Object | NoneClass | None, pairs: dict[str, Object]
    ) -> None:
        if not stores(type(self)):
            super()._take_in(other, pairs)
            return
        for key, value in given(other, pairs, "update"):
            self.at_put(key, value)

    def __or__(self, other: object) -> Self:
        if merge_operand(other) is None:
            return NotImplemented
        return self._merged(self, cast("Object", other))

    def _merged(self, left: Object, right: Object) -> Self:
        # The class called with the left operand, as Python calls it, so an
        # `__init__` that asks for one is handed it.
        made = type(self)(left)
        made._take_in(right, {})
        return made

    def __ror__(self, other: object) -> Self:
        # `dict | OrderedDict` answers an `OrderedDict` in CPython: the
        # subclass's reflected operator runs first.
        if _mapping_data(other) is None:
            return NotImplemented
        return self._merged(cast("Object", other), self)

    def move_to_end(
        self, key: Object, last: Boolean | NoneClass | None = None
    ) -> NoneClass:
        try:
            self._native().move_to_end(key, last=_unwrap_bool(last, True))
        except KeyError as exc:
            reraise_programs_own(exc)
            raise no_key(self, key) from None
        return none

    def popitem(self, last: Boolean | NoneClass | None = None) -> Tuple:
        try:
            k, v = self._native().popitem(last=_unwrap_bool(last, True))
        except KeyError as exc:
            reraise_programs_own(exc)
            raise nothing_to_remove(self) from None
        return Tuple(k, v)

    @recursive_repr(fillvalue="...")
    def __str__(self) -> str:
        if not self._data:
            return f"{type(self).__name__}()"
        return f"{type(self).__name__}({Dict._wrapping(_read_by_key(self))!r})"
