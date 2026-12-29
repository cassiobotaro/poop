"""The read side of a mapping, shared by `Dict` and `FrozenDict`.

The same move `_BytesLikeMixin` makes for `bytes` and `bytearray`: Python 3.15's
`frozendict` answers exactly `dict`'s read messages (`get`, `keys`, `values`,
`items`, `copy`, `fromkeys`, and the protocol behind `at`, `includes`, `len`
and iteration) and none of its writes, so the read side is written once here
and each class keeps what really differs — `Dict` its mutators and `|=`,
`FrozenDict` its hash, and each its own `|` and repr.

Every message reads `_data`, the raw `dict` the concrete class declares as its
slot; `_wrapping` builds an instance over one a call hands over.
"""

from typing import TYPE_CHECKING, Any, ClassVar, Self, cast

from poop.types._argument import a_collection, a_pair
from poop.types._at import no_key
from poop.types._iterable_mixin import _IterableMixin
from poop.types._raised import reraise_programs_own
from poop.types._unequal import programs_own, written_by_program
from poop.types._unwrap import _is_absent
from poop.types._value_eq import _ValueEqMixin
from poop.types.boolean import to_boolean
from poop.types.dict_items import DictItems
from poop.types.dict_key_iterator import DictKeyIterator
from poop.types.dict_keys import DictKeys
from poop.types.dict_values import DictValues
from poop.types.int import Int
from poop.types.mapping_proxy import _behind, entries_of
from poop.types.none import none
from poop.types.object import Object

# circular: string imports the mixins this module does
lazy from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Mapping

    from poop.types.boolean import Boolean
    from poop.types.dict_reverse_key_iterator import DictReverseKeyIterator
    from poop.types.none import NoneClass


def stores(cls: type) -> bool:
    """Whether the program's class writes how an entry is stored.

    Its `__setitem__` is its `at_put`. Python's `OrderedDict`, `ChainMap` and
    `Counter` store every entry through it, whatever message brought the
    entry; `dict` itself does so in `fromkeys` alone.
    """
    return programs_own(cls, "at_put")


def compared(mapping: _MappingMixin, entries: object) -> object:
    """What Python's `Mapping` compares: the entries a program's `items` answers.

    `ChainMap` and the weak dictionaries take their `==` from it; `dict` has
    its own.
    """
    if not programs_own(type(mapping), "items"):
        return entries
    data: dict[Object, Object] = {}
    for pair in mapping.items():
        key, value = a_pair(pair, "items")
        data[key] = value
    return data


def given(
    other: object, pairs: Mapping[str, Object], selector: str
) -> Iterator[tuple[Object, Object]]:
    """The entries an `update` is handed, in the order Python stores them."""
    entries = entries_of(other)
    if entries is not None:
        yield from entries.items()
    elif not _is_absent(other):
        for pair in a_collection(other, selector):
            key, value = a_pair(pair, selector)
            yield key, value
    for name, value in pairs.items():
        yield Str(name), value


class _MappingMixin(_ValueEqMixin, _IterableMixin[Object], Object, name="dict"):  # noqa: PLW1641 — each class hashes by value or not at all
    """A mapping, and a collection like any other.

    The iterable mixin's messages iterate what CPython iterates, the keys, so
    `d.map(block)` matches `map(f, d)` and `d.items().map(...)` is the
    pair-shaped spelling.
    """

    __slots__ = ()
    _data: dict[Object, Object]
    _eq_attr: ClassVar[str] = "_data"
    # `dict == frozendict` is True by value in CPython, both ways, as `set ==
    # frozenset` is; the group is what lets `_ValueEqMixin` say so.
    _eq_group: ClassVar[str | None] = "mapping"
    # Whether Python reads this class by its `keys`, and not whole, into a `dict`.
    _walks_its_own_way: ClassVar[bool] = False
    # Whether `dict | self` is left to this class's `__ror__`.
    _reflects_or: ClassVar[bool] = False

    @classmethod
    def _wrapping(cls, data: dict[Object, Object]) -> Self:
        """A `cls` over `data`, a raw dict this call hands over."""
        wrapped = cls()
        # The slot is the concrete class's (`Dict`, `FrozenDict`), not the
        # mixin's; ty reads `Self` as the mixin and sees no slot for it.
        wrapped._data = data  # ty: ignore[missing-slot]
        return wrapped

    def at(self, key: Object) -> Object:
        return self._read(key)

    def __getitem__(self, key: Object) -> Object:
        # Satisfies the mapping protocol (`{**d}` merge / `**d` unpacking
        # read `d[k]`). User subscript syntax stays forbidden by no_subscript.
        return self._read(key)

    def _read(self, key: Object) -> Object:
        """The value under `key`, or what `__missing__` answers for it.

        `at` and `__getitem__` both read here rather than through each other:
        a program's `__getitem__` gives its class `at` (ADR 287), so an
        override that sends `super().at(key)` would come back to itself.
        """
        try:
            return self._data[key]
        except KeyError as exc:
            reraise_programs_own(exc)
        return self.__missing__(key)

    def __missing__(self, key: Object) -> Object:
        """What a key the mapping lacks answers: a subclass's own, as in Python."""
        raise no_key(self, key)

    def get(
        self, key: Object, default: Object | NoneClass = none
    ) -> Object | NoneClass:
        return self._data.get(key, default)

    def includes(self, key: Object) -> Boolean:
        return to_boolean(key in self)

    def __eq__(self, other: object) -> Boolean:
        # CPython: ``dict == mappingproxy`` is True by value. A MappingProxy is
        # not a mapping here, so _ValueEqMixin would return ``false`` and
        # (being a real value, not NotImplemented) suppress MappingProxy's
        # reflected __eq__. Unwrap the proxy here so the comparison stays
        # symmetric.
        #
        # Any mapping (incl. OrderedDict/DefaultDict subclasses, and the
        # frozen kind) compares by its underlying data. _ValueEqMixin's
        # ``isinstance(other, type(self))`` is asymmetric for subclasses —
        # ``OrderedDict == dict`` would wrongly be ``false`` (and reflected
        # dispatch makes both directions false). The ``_data`` comparison
        # keeps CPython's semantics, including the order-sensitive
        # ``OrderedDict == OrderedDict``.
        other = _behind(other)
        if not isinstance(other, _MappingMixin):
            return super().__eq__(other)
        if (
            other._reflects_or
            and not self._reflects_or
            and written_by_program(other, "__eq__")
        ):
            # A `dict` does not know a `ChainMap`, so Python asks that one.
            return cast("Boolean", NotImplemented)
        return to_boolean(self._entries() == other._entries())

    def _entries(self) -> object:
        """What an `==` compares, which a mapping's own `items` may answer."""
        return self._data

    @classmethod
    def fromkeys(
        cls, iterable: Iterable[Object], value: Object | NoneClass | None = None
    ) -> Self:
        fill: Object = none if _is_absent(value) else value
        if stores(cls):
            made: Any = cls()
            for key in a_collection(iterable, "fromkeys"):
                made.at_put(key, fill)
            return made
        return cls._wrapping(dict.fromkeys(a_collection(iterable, "fromkeys"), fill))

    def copy(self) -> Self:
        # Left to each class: a `Dict` copies, a `FrozenDict` answers itself.
        raise NotImplementedError

    def keys(self) -> DictKeys:
        return DictKeys(self)

    def values(self) -> DictValues:
        return DictValues(self)

    def items(self) -> DictItems:
        return DictItems(self)

    # `do` is deliberately *not* overridden here. An element of a dict is its
    # key, for `do` as for `map`, `filter`, `sorted`, `min`, `max` and `iter`
    # on the same receiver: a `do` over `(key, value)` pairs would give one
    # receiver two answers to "what is an element of a dict", and `do` is the
    # message `no_loops` names as the substitute for `for k in d`, which walks
    # the keys in Python. The mixin's `do` walks `__iter__` like its siblings,
    # and carries the same mutation guard, worded from the receiver.
    # `d.items().do(...)` is the pair spelling, and answers `Tuple`s.

    def len(self) -> Int:
        return Int(len(self._data))

    def __len__(self) -> int:
        return len(self._data)

    def __iter__(self) -> Iterator[Object]:
        return iter(self._data)

    def iter(self) -> DictKeyIterator:
        return DictKeyIterator(self._data)

    def reversed(self) -> DictReverseKeyIterator:
        # `reversed(d)` yields the keys in reverse in CPython, which is what
        # `d.keys().reversed()` answers — and the receiver `no_reversed` names
        # gets a substitute of its own.
        return DictKeys(self).reversed()

    def __contains__(self, item: object) -> bool:
        return item in self._data

    def _pairs(self) -> str:
        """`k: v, …` — the body of both reprs."""
        return ", ".join(f"{k!r}: {v!r}" for k, v in self._data.items())
