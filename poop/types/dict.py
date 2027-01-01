from collections.abc import Iterable
from reprlib import recursive_repr
from typing import TYPE_CHECKING, Self, cast, overload

from poop.types._argument import a_collection, a_pair
from poop.types._at import no_key, nothing_to_remove
from poop.types._mapping import _MappingMixin
from poop.types._raised import reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.mapping_proxy import entries_of
from poop.types.none import none
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from poop.types.none import NoneClass
    from poop.types.object import Object


class Dict(_MappingMixin, name="dict"):
    """The mutable mapping: `_MappingMixin`'s read side plus the writes."""

    __slots__ = ("_data",)
    __hash__ = None

    def __init__(self) -> None:
        self._data: dict[Object, Object] = {}

    def at_put(self, key: Object, val: Object) -> Dict:
        self._data[key] = val
        return self

    def clear(self) -> NoneClass:
        self._data.clear()
        return none

    def copy(self) -> Dict:
        return Dict._wrapping(dict(entries_of(self) or {}))

    def __or__(self, other: object) -> Dict:
        # `dict | frozendict` is a dict in CPython: the left operand's kind.
        # A `ChainMap` is a mapping but not a dict, so CPython's `dict.__or__`
        # declines it and `ChainMap.__ror__` answers a `ChainMap`.
        if not isinstance(other, _MappingMixin) or other._reflects_or:
            return NotImplemented
        return Dict._wrapping({**(entries_of(self) or {}), **(entries_of(other) or {})})

    def __ior__(self, other: object) -> Self:
        # CPython's ``dict.__ior__`` is ``dict.update``: any mapping, or a
        # collection of pairs (ADR 305). Declined for the rest, so the refusal
        # is the operator's; never for a mapping that is not a Dict, whose
        # reflected ``__ror__`` would rebind the name to a fresh Dict and
        # leave an alias at the unchanged original.
        if entries_of(other) is None and not isinstance(other, Iterable):
            return NotImplemented
        self._take_in(cast("Object", other), {})
        return self

    @overload
    def pop(self, key: Object) -> Object: ...
    @overload
    def pop[D](self, key: Object, default: D) -> Object | D: ...
    def pop[D](self, key: Object, default: D | MISSING = MISSING) -> Object | D:
        if default is MISSING:
            # Only the asserting form can fail: `pop(key, default)` answers the
            # default instead, which is why it is left to CPython.
            try:
                return self._data.pop(key)
            except KeyError as exc:
                reraise_programs_own(exc)
                raise no_key(self, key) from None
        return self._data.pop(key, default)

    def popitem(self) -> Tuple:
        try:
            k, v = self._data.popitem()
        except KeyError as exc:
            reraise_programs_own(exc)
            raise nothing_to_remove(self) from None
        return Tuple(k, v)

    def setdefault(self, key: Object, default: Object = none) -> Object:
        # CPython defaults the fill value to None — `d.setdefault(k)` returns
        # `none` and stores `k: none`, as `get` defaults to `none`.
        return self._data.setdefault(key, default)

    def update(
        self, other: Object | NoneClass | None = None, /, **pairs: Object
    ) -> NoneClass:
        self._take_in(other, pairs)
        return none

    def _take_in(
        self, other: Object | NoneClass | None, pairs: dict[str, Object]
    ) -> None:
        """`update`, for the callers Python has go past a program's own.

        The constructor of an `OrderedDict` or a `defaultdict`, and `|=`, never
        send the `update` a program's class wrote.
        """
        # CPython's dict.update accepts a mapping, an object read by its
        # `keys` (ADR 304), or an iterable of key/value pairs, e.g.
        # ``d.update([(k1, v1), (k2, v2)])`` — not just another dict.
        #
        # Both halves of `dict.update([E], **F)` are optional there, and here:
        # `d.update()` is a no-op, and `d.update(b=2)` takes the keyword pair
        # exactly as the *constructor* one line of POOP away does (`dict(b=2)`).
        # An absent mapping is `_is_absent`, the test every other optional
        # argument in the language uses.
        other_data = entries_of(other)
        if other_data is not None:
            self._data.update(other_data)
        elif not _is_absent(other):
            # Each pair is a POOP Tuple — itself a 2-element iterable, so
            # dict.update unpacks it and raises the faithful ValueError on a
            # wrong-length element.
            # The cast stays: `a_pair` answers a collection, and only
            # unpacking it would prove the length — which is what `dict.update`
            # does next, with CPython's own `length 3; 2 is required` sentence
            # for a pair that is not one.
            self._data.update(
                cast(
                    "Iterable[tuple[Object, Object]]",
                    (a_pair(p, "update") for p in a_collection(other, "update")),
                )
            )
        # After the mapping, as CPython applies them: a name given both ways
        # wins as a keyword. The keys arrive as raw `str` — CPython's `**`
        # demands them — and are stored as `Str`, the key a `{"b": 2}` literal
        # would have written.
        for name, value in pairs.items():
            self._data[Str(name)] = value

    # A dict can hold itself as a value — the same cycle `List` guards against,
    # and the same ellipsis CPython prints for it. See the note on `List`.
    @recursive_repr(fillvalue="{...}")
    def __str__(self) -> str:
        return "{" + self._pairs() + "}"
