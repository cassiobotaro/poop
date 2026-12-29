import operator
from collections.abc import Iterable
from reprlib import recursive_repr
from typing import TYPE_CHECKING, Any, ClassVar, cast

from poop.types._argument import a_collection
from poop.types._iterable_mixin import _IterableMixin
from poop.types._unequal import written_by_program
from poop.types.boolean import false, to_boolean
from poop.types.frozen_set import FrozenSet
from poop.types.int import Int
from poop.types.mapping_proxy import MappingProxy
from poop.types.object import Object
from poop.types.set import Set
lazy from poop.types.chain_map import ChainMap

# circular: dict_items imports _dict_view
lazy from poop.types.dict_items import DictItems

# circular: dict_keys imports _dict_view
lazy from poop.types.dict_keys import DictKeys
lazy from poop.types.ordered_dict import OrderedDict

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Set as AbstractSet

    from poop.types._mapping import _MappingMixin
    from poop.types.boolean import Boolean

    type _SetLike = _SetLikeView[Any] | Set | FrozenSet


def _elements(other: object) -> set[Object]:
    """A set-algebra operand as a plain set of its elements.

    CPython's set-like views take *any iterable* for ``| & - ^`` and for
    ``isdisjoint`` — ``{"a": 1}.keys() | ["a", "c"]`` is valid — so the operand
    is only iterated, never asked for an internal slot. Every POOP collection
    is Python-iterable, so the cast states what the runtime already
    guarantees; a non-iterable operand never reaches here, declined by
    ``_operand`` for an operator and refused by ``a_collection`` for
    ``isdisjoint`` — the same split ``_set_algebra`` keeps for the set forms.
    """
    return set(cast("Iterable[Object]", other))


def _operand(other: object) -> set[Object] | None:
    """``_elements(other)`` for a set *operator*, or ``None`` to decline.

    ``isdisjoint`` is a message and refuses a scalar through ``a_collection``.
    An operator handed one answers ``NotImplemented`` instead, so the refusal
    is the sentence every other operator in the language gives —
    ``dict_keys does not understand #| with an int`` — rather than the
    ``'int' object is not iterable`` that ``set(5)`` raises.
    """
    if isinstance(other, Iterable):
        return _elements(other)
    return None


def _set_like(other: object) -> _SetLike | None:
    """``other`` itself when it is set-like, else ``None``.

    The asymmetry CPython keeps: ``dict_keys <= list`` is a ``TypeError``
    though ``dict_keys | list`` is fine, so the comparison operators need the
    narrower question. Set-like means the two set-like views (``dict_values``
    is not one) or a ``Set`` / ``FrozenSet``.

    The test is deliberately not ``_set_algebra``'s own ``_other_set``: that
    one makes a ``Set``/``FrozenSet`` claim the operand,
    and here they must instead answer ``NotImplemented`` so the view's
    reflected operator runs — CPython's ``frozenset({1}) | {2: 3}.keys()`` is
    a ``set``, not a ``frozenset``.
    """
    if isinstance(other, (DictKeys, DictItems, Set, FrozenSet)):
        return other
    return None


def _all_in(members: _SetLike, other: _SetLike) -> bool:
    """Whether ``other`` holds every one of ``members``.

    Asked one by one, as CPython asks, rather than through two plain sets: the
    pairs of ``{"a": [1]}.items()`` cannot be hashed, and a view of them is
    still compared with another.
    """
    return all(member in other for member in members)


class _DictView[T: Object](_IterableMixin[T], Object, name="object"):
    """Base for the live Dict views (keys / values / items).

    Mirrors the ``_iterator_base.py`` pattern: a shared skeleton, with the
    repr reading the CPython name the ``name=`` class keyword cloaked the
    view under. Subclasses declare ``__slots__ = ()`` and override the
    ``_repr_items()`` hook (the inner repr text differs per view), plus the
    iteration / set-algebra / comparison members that genuinely differ.
    Only the truly-identical skeleton lives here.
    """

    __slots__ = ("_dict",)

    def __init__(self, dict_: _MappingMixin) -> None:
        self._dict: _MappingMixin = dict_

    def len(self) -> Int:
        return Int(len(self._dict))

    def __len__(self) -> int:
        return len(self._dict)

    @property
    def mapping(self) -> MappingProxy:
        return MappingProxy(self._dict)

    def _repr_items(self) -> str:
        raise NotImplementedError

    # A dict can hold a view of itself, and the fill value is the one Python uses.
    @recursive_repr(fillvalue="...")
    def __str__(self) -> str:
        name = type(self).__name__
        # Python's views of a `ChainMap` show the chain they read.
        if isinstance(self._dict, ChainMap):
            kind = name.removeprefix("dict_").capitalize()
            return f"{kind}View({self._dict!r})"
        # Python names an `OrderedDict`'s views apart: `odict_keys`.
        if isinstance(self._dict, OrderedDict):
            name = f"o{name}"
        return f"{name}([{self._repr_items()}])"


class _SetLikeView[T: Object](_DictView[T], name="object"):
    """The set algebra and comparisons `dict_keys` and `dict_items` share.

    The two views differ only in what their own side is — the keys view
    itself, or a set of `Tuple` pairs. `_own` is that difference; everything
    else is written once. `isdisjoint` keeps a one-line `def` on each class —
    it is a message, and a wrong-arity report names the function's owner —
    over the one body `_isdisjoint` holds here.
    """

    __slots__ = ()
    # A set compared with one asks it back: `{"a"} == d.keys()`.
    _compares: ClassVar[bool] = True
    # Set-like and compared by contents, which change under it: unhashable,
    # as in CPython. `dict_values` is neither, and hashes by identity.
    __hash__ = None

    def _isdisjoint(self, other: object) -> Boolean:
        """`isdisjoint`'s one body; each view keeps the `def` for its qualname."""
        others: Iterable[Object] = a_collection(other, "isdisjoint")
        # Asked of the view, which looks a pair up by its key and hashes no
        # value, and only until one is found, as CPython does.
        return to_boolean(not any(member in self for member in others))

    def _own(self) -> AbstractSet[Object]:
        """The receiver's own side, as something a `set` operator accepts."""
        raise NotImplementedError

    def _algebra(
        self,
        other: object,
        op: Callable[[AbstractSet[Object], AbstractSet[Object]], AbstractSet[Object]],
    ) -> Set:
        raw = _operand(other)
        if raw is None:
            return NotImplemented
        return Set(*op(self._own(), raw))

    def _reflected(
        self,
        other: object,
        op: Callable[[AbstractSet[Object], AbstractSet[Object]], AbstractSet[Object]],
    ) -> Set:
        raw = _operand(other)
        if raw is None:
            return NotImplemented
        return Set(*op(raw, self._own()))

    def __or__(self, other: object) -> Set:
        return self._algebra(other, operator.or_)

    def __ror__(self, other: object) -> Set:
        return self._reflected(other, operator.or_)

    def __and__(self, other: object) -> Set:
        if not isinstance(other, Iterable):
            return NotImplemented
        # The operand's members are the ones kept, so they alone are hashed: a
        # view holding an unhashable value still answers which it shares.
        return Set(*(member for member in other if member in self))

    __rand__ = __and__

    def __sub__(self, other: object) -> Set:
        return self._algebra(other, operator.sub)

    def __rsub__(self, other: object) -> Set:
        return self._reflected(other, operator.sub)

    def __xor__(self, other: object) -> Set:
        return self._algebra(other, operator.xor)

    def __rxor__(self, other: object) -> Set:
        return self._reflected(other, operator.xor)

    def __eq__(self, other: object) -> Boolean:
        # Equality answers false for a non-set-like operand rather than
        # raising, exactly as `dict.keys() == [...]` does in CPython.
        members = _set_like(other)
        if members is None:
            # Not `unequal`, which asks back any class that `_compares`: two
            # that decline each other would leave CPython to answer a `bool`.
            return NotImplemented if written_by_program(other, "__eq__") else false
        return to_boolean(len(self) == len(members) and _all_in(self, members))

    def __le__(self, other: object) -> Boolean:
        members = _set_like(other)
        if members is None:
            return NotImplemented  # foreign operand -> faithful TypeError
        return to_boolean(len(self) <= len(members) and _all_in(self, members))

    def __lt__(self, other: object) -> Boolean:
        members = _set_like(other)
        if members is None:
            return NotImplemented
        return to_boolean(len(self) < len(members) and _all_in(self, members))

    def __ge__(self, other: object) -> Boolean:
        members = _set_like(other)
        if members is None:
            return NotImplemented
        return to_boolean(len(self) >= len(members) and _all_in(members, self))

    def __gt__(self, other: object) -> Boolean:
        members = _set_like(other)
        if members is None:
            return NotImplemented
        return to_boolean(len(self) > len(members) and _all_in(members, self))
