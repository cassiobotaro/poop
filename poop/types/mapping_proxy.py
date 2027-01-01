from typing import TYPE_CHECKING, Any, cast, final

from poop.types._at import no_key
from poop.types._iterable_mixin import _IterableMixin
from poop.types._raised import reraise_programs_own
from poop.types._unequal import programs_own, unequal
from poop.types.boolean import to_boolean
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object

# circular: _mapping imports mapping_proxy
lazy from poop.types._argument import a_collection
lazy from poop.types._mapping import _MappingMixin

# circular: dict imports mapping_proxy
lazy from poop.types.dict import Dict

if TYPE_CHECKING:
    from collections.abc import Iterator

    from poop.types.boolean import Boolean
    from poop.types.dict_items import DictItems
    from poop.types.dict_key_iterator import DictKeyIterator
    from poop.types.dict_keys import DictKeys
    from poop.types.dict_reverse_key_iterator import DictReverseKeyIterator
    from poop.types.dict_values import DictValues
    from poop.types.none import NoneClass


def _mapping_data(other: object) -> dict[Object, Object] | None:
    """The raw dict behind a mapping operand, or `None` when it is not one.

    A `MappingProxy` stands for the mapping it wraps; a `Dict` or `FrozenDict`
    is one. Every site that takes a mapping operand asks both questions here,
    so none of them leaves the proxy out. The `None` is what lets a caller
    decline: reading `other._data` off any operand would make `proxy | 5`
    answer `int does not understand #_data`, a POOP internal, where CPython
    answers `unsupported operand type(s)`.
    """
    if isinstance(other, MappingProxy):
        other = other._dict
    if isinstance(other, _MappingMixin):
        return other._data
    return None


def _behind(value: object) -> object:
    """The mapping a proxy stands for, or `value` itself."""
    return value._dict if isinstance(value, MappingProxy) else value


def merge_operand(other: object) -> dict[Object, Object] | None:
    """The raw dict `self | other` merges in, or `None` where `self` declines.

    A `ChainMap` is a mapping but no `dict`: Python's `dict` declines it, and
    its `__ror__` answers a `ChainMap`.
    """
    if isinstance(other, _MappingMixin) and other._reflects_or:
        return None
    return _mapping_data(other)


def entries_of(value: object) -> dict[Object, Object] | None:
    """The entries `dict(value)` and `d.update(value)` read, or `None`.

    A mapping's own, or, as in Python, those of any object that answers its
    `keys` and is read at each: a program's class, a `Sqlite3.Row`,
    `Os.environ`.
    """
    if isinstance(value, (MappingProxy, _MappingMixin)):
        return _read_by_key(value)
    if (held_elsewhere := getattr(type(value), "_entries", None)) is not None:
        # A managed `dict`, whose entries its manager's server holds.
        return held_elsewhere(value)
    if not isinstance(value, Object):
        return None
    held = {name for cls in type(value).__mro__ for name in vars(cls)}
    if not {"keys", "at"} <= held:
        return None
    return _keyed(value)


def _read_by_key(value: MappingProxy | _MappingMixin) -> dict[Object, Object]:
    """A mapping's entries, as `dict(value)` reads them.

    Python copies a `dict` whole, whatever else its class overrides, until the
    class writes an `__iter__`. An `OrderedDict` and a `ChainMap` walk in their
    own way too, and it asks all of those for their `keys` and for each value.
    """
    mapping = cast("_MappingMixin", _behind(value))
    kind = type(mapping)
    walks = kind._walks_its_own_way or programs_own(kind, "__iter__")
    if walks and (programs_own(kind, "keys") or programs_own(kind, "at")):
        return _keyed(mapping)
    return mapping._data


def _keyed(keyed: Any) -> dict[Object, Object]:  # noqa: ANN401 — whatever answers `keys` and `at`
    return {key: keyed.at(key) for key in a_collection(keyed.keys(), "keys")}


@final
class MappingProxy(_IterableMixin[Object], Object, name="mappingproxy"):
    """Read-only view over a mapping. Mirrors types.MappingProxyType."""

    __slots__ = ("_dict",)
    __hash__ = None

    def __init__(self, dict_: _MappingMixin) -> None:
        self._dict = dict_

    def at(self, key: Object) -> Object:
        # Not `self._dict.at(key)`: the message must name the receiver the
        # user sent it to, not the Dict behind the proxy.
        try:
            return self._dict[key]
        except KeyError as exc:
            reraise_programs_own(exc)
            raise no_key(self, key) from None

    def get(
        self, key: Object, default: Object | NoneClass = none
    ) -> Object | NoneClass:
        return self._dict.get(key, default)

    def includes(self, key: Object) -> Boolean:
        return self._dict.includes(key)

    def keys(self) -> DictKeys:
        return self._dict.keys()

    def values(self) -> DictValues:
        return self._dict.values()

    def items(self) -> DictItems:
        return self._dict.items()

    def len(self) -> Int:
        return Int(len(self._dict))

    def __len__(self) -> int:
        return len(self._dict)

    def __iter__(self) -> Iterator[Object]:
        return iter(self._dict)

    def iter(self) -> DictKeyIterator:
        return self._dict.iter()

    def reversed(self) -> DictReverseKeyIterator:
        return self._dict.reversed()

    __reversed__ = reversed

    def __contains__(self, item: object) -> bool:
        return item in self._dict

    def copy(self) -> _MappingMixin:
        # `copy` is the one read message the mixin leaves to each class: a
        # `Dict` copies, a `FrozenDict` answers itself, as in CPython.
        return self._dict.copy()

    def __eq__(self, other: object) -> Boolean:
        other_data = _mapping_data(other)
        if other_data is None:
            return unequal(other)
        return to_boolean(self._dict._data == other_data)

    def __or__(self, other: object) -> Dict:
        # Asked of the mappings themselves, as CPython does, so the answer is
        # of the kind they give: an `OrderedDict` on either side answers one.
        if merge_operand(other) is None:
            return NotImplemented  # foreign operand -> faithful TypeError
        return cast("Dict", self._dict) | _behind(other)

    def __ror__(self, other: object) -> Dict:
        if _mapping_data(other) is None:
            return NotImplemented
        return cast("Dict", _behind(other)) | self._dict

    # `str` is the mapping's own, and only `repr` names the proxy, as in Python.
    def __str__(self) -> str:
        return str(self._dict)

    def __repr__(self) -> str:
        return f"mappingproxy({self._dict!r})"
