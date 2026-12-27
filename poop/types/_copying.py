"""What `copy` does with a POOP object, and the slots a program writes for it.

`copy.deepcopy` hands `__deepcopy__` its memo, `copy.copy` hands `__setstate__`
the attributes and reads what `__getstate__` and `__reduce__` answer, all as
Python's own values. A program's class writes these methods in POOP's, so each
is adapted where its class is built
(`doc/adr/0307-a-program-s-copy-and-template-hooks-are-handed-poop-values.md`).

A POOP object holds its state in a native one, which Python's own `copy` would
hand the copy as it is, so `shallow` and `deep` copy what it holds
(`doc/adr/0335-a-copy-holds-a-storage-of-its-own.md`).
"""

import copy
import itertools
from collections.abc import Iterable, MutableMapping
from functools import cache, wraps
from typing import TYPE_CHECKING, Any, cast, override

from poop.types import mirrors
from poop.types._unequal import programs_own
from poop.types._wrappers import Wrappers
lazy from poop.types import object as _object
lazy from poop.types._bridge import to_poop, to_python
lazy from poop.types._hooked import rehooked
lazy from poop.types._raw import _faithful
lazy from poop.types.dict import Dict
lazy from poop.types.frozen_dict import FrozenDict
lazy from poop.types.none import none
lazy from poop.types.range import Range
lazy from poop.types.re_ import Match
lazy from poop.types.slice import Slice
lazy from poop.types.string import Str
lazy from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from poop.types.object import Object

_MISSING = object()


class MemoEntries(MutableMapping[Any, Any]):
    """`copy`'s memo read and written with POOP's values, over the memo itself.

    `copy` keys it by `id`, an `int`, which a program reads as an `Int`.
    """

    def __init__(self, native: dict[Any, Any]) -> None:
        self.native = native

    @override
    def __getitem__(self, key: object) -> object:
        return to_poop(self.native[to_python(key)])

    @override
    def __setitem__(self, key: object, value: object) -> None:
        self.native[to_python(key)] = value

    @override
    def __delitem__(self, key: object) -> None:
        del self.native[to_python(key)]

    @override
    def __iter__(self) -> Iterator[object]:
        return (to_poop(key) for key in self.native)

    @override
    def __len__(self) -> int:
        return len(self.native)


def native_memo(memo: Dict) -> dict[Any, Any]:
    """The `dict` `copy` keeps its memo in, for the `Dict` a program passes on."""
    entries: object = memo._data
    if isinstance(entries, MemoEntries):
        return entries.native
    return {to_python(key): value for key, value in memo._data.items()}


def _deepcopy(method: Callable[..., object]) -> Callable[..., object]:
    @wraps(method)
    def send(self: object, memo: object) -> object:
        if type(memo) is dict:
            entries = MemoEntries(cast("dict[Any, Any]", memo))
            memo = Dict._wrapping(cast("dict[Object, Object]", entries))
        return method(self, memo)

    return send


def _reduce(method: Callable[..., object]) -> Callable[..., object]:
    @wraps(method)
    def send(self: object) -> object:
        return _native_reduction(method(self))

    return send


def _reduce_ex(method: Callable[..., object]) -> Callable[..., object]:
    @wraps(method)
    def send(self: object, protocol: object) -> object:
        return _native_reduction(method(self, to_poop(protocol)))

    return send


def _getstate(method: Callable[..., object]) -> Callable[..., object]:
    @wraps(method)
    def send(self: object) -> object:
        return _native_state(method(self))

    return send


def _setstate(method: Callable[..., object]) -> Callable[..., object]:
    @wraps(method)
    def send(self: object, state: object) -> object:
        return method(self, _poop_state(state))

    return send


def _native_state(state: object) -> object:
    """A state as `copy` sets it: attributes under native names, or as it is."""
    if isinstance(state, Dict):
        return {_faithful(name): value for name, value in state._data.items()}
    if isinstance(state, Tuple) and len(state._items) == 2:
        return tuple(_native_state(part) for part in state._items)
    return None if state is none else state


def _poop_state(state: object) -> object:
    """The reverse of `_native_state`, for the state `copy` hands back."""
    if type(state) is dict:
        attributes = cast("dict[Any, Object]", state)
        return Dict._wrapping({to_poop(name): v for name, v in attributes.items()})
    if type(state) is tuple:
        return Tuple(*(cast("Object", _poop_state(part)) for part in state))
    return none if state is None else state


def _walks(value: object) -> bool:
    return hasattr(type(value), "__iter__")


def _native_reduction(answered: object) -> object:
    """What `__reduce__` answered, as the native `tuple` `copy` reads.

    The class to call, its arguments, then a state, items to append and
    entries to set, each of which may be absent.
    """
    if isinstance(answered, Str):
        return answered._value
    parts = list(cast("Iterable[object]", answered)) if _walks(answered) else []
    if not 2 <= len(parts) <= 6 or not _walks(parts[1]):
        raise mirrors.TypeError(
            "to be copied, an object must answer a tuple of two to six items: "
            "what makes it again, the tuple of arguments it is called with, and "
            "what is set on it"
        )
    parts = [None if part is none else part for part in parts]
    arguments = parts[1]
    if isinstance(arguments, Tuple):
        parts[1] = arguments._items
    if len(parts) > 2:
        parts[2] = _native_state(parts[2])
    return tuple(parts)


# Each slot adapted in a program's class body (`PoopMeta.__new__`).
COPY_SLOTS: dict[str, Callable[[Callable[..., object]], Callable[..., object]]] = {
    "__deepcopy__": _deepcopy,
    "__reduce__": _reduce,
    "__reduce_ex__": _reduce_ex,
    "__getstate__": _getstate,
    "__setstate__": _setstate,
}


# --- a copy of an object, and of what it holds ---

# What answers the pieces of a copy when a class writes it, in Python's order.
_REDUCTIONS = ("__reduce_ex__", "__reduce__")

# The slots that hold the items a collection is made of. Any other plain
# container is an attribute, which a shallow copy shares as Python's does.
_ITEMS = frozenset({"_data", "_items"})

# The iterators Python copies whole, over a native one that yields POOP values.
_WALKS = frozenset(
    {
        "arrayiterator",
        "bytearray_iterator",
        "bytes_iterator",
        "dict_itemiterator",
        "dict_reverseitemiterator",
        "range_iterator",
        "str_iterator",
    }
)


@cache
def _unchanging() -> frozenset[type]:
    """What cannot change though it holds POOP values: Python answers itself."""
    return frozenset({FrozenDict, Match, Range, Slice})


@cache
def _slots(kind: type) -> tuple[str, ...]:
    """Every slot of the mirrors `kind` is built from."""
    names: list[str] = []
    for klass in kind.__mro__:
        held = vars(klass).get("__slots__", ())
        names += (held,) if isinstance(held, str) else held
    return tuple(name for name in names if not name.startswith("__"))


def _held(value: object) -> dict[str, Any]:
    """What `value` holds in each slot that is filled."""
    slots = {name: getattr(value, name, _MISSING) for name in _slots(type(value))}
    return {name: held for name, held in slots.items() if held is not _MISSING}


def _reduces(kind: type) -> bool:
    """Whether `kind`, or a mirror under it, says how it is made again."""
    # A program may assign its class the method later; a mirror never changes.
    asked = _says_how if kind.__module__ == "__main__" else _mirror_says_how
    return asked(kind)


def _says_how(kind: type) -> bool:
    return any(
        name in vars(klass)
        for klass in kind.__mro__
        if klass is not object
        for name in _REDUCTIONS
    )


_mirror_says_how = cache(_says_how)


def _walked(value: Any) -> Iterator[object]:  # noqa: ANN401 — an iterator of POOP's
    """What `value`, an iterator, has still to answer, which it still answers.

    Python's own iterator of a `str` can be copied; the one that wraps each
    character for POOP reads from it, and a copy of it would read from the same.
    """
    value._iter, twin = itertools.tee(value._iter)
    return twin


def _shared(value: Any, name: str, held: object) -> object:  # noqa: ANN401 — a mirror
    """A slot's own copy, one level deep."""
    if isinstance(held, (_object.Object, type)):
        return held
    if type(held) in (dict, list, set) and name not in _ITEMS:
        return held
    if name == "_iter" and type(value).__name__ in _WALKS:
        return _walked(value)
    if type(held) is map:
        shape, *walked = cast("Any", held.__reduce__()[1])
        if type(walked[0]) in (enumerate, zip):
            # An `enumerate` or a `zip` of POOP's: the one to copy is Python's,
            # which counts for itself and shares what it walks.
            return map(shape, copy.copy(walked[0]))
    return copy.copy(held)


def _itself(value: object, held: dict[str, Any], copies: dict[str, Any]) -> bool:
    """Whether `value` cannot change, so Python hands it back as its own copy.

    One that holds nothing but Python's own unchanging values. A setting kept
    as a POOP value can be assigned another.
    """
    return type(value).__module__ != "__main__" and all(
        copies[name] is native
        and native is not None
        and not isinstance(native, _object.Object)
        for name, native in held.items()
    )


def _filled(
    value: object,
    twin: Any,  # noqa: ANN401 — of `value`'s class
    held: dict[str, Any],
    copies: dict[str, Any],
) -> None:
    """Give `twin` the copies, each asking and standing for `twin`."""
    for name, native in copies.items():
        object.__setattr__(twin, name, native)
        if native is held[name]:
            continue
        rehooked(native, value, twin)
        Wrappers.copied(value, held[name], native, twin)


def _state(value: object) -> object:
    """The attributes a program's object is copied with."""
    if programs_own(type(value), "__getstate__"):
        return cast("Any", value).__getstate__()
    return dict(vars(value)) if hasattr(value, "__dict__") else None


def _set(twin: Any, state: Any) -> None:  # noqa: ANN401 — any object, any state
    if not state:
        return
    if programs_own(type(twin), "__setstate__"):
        twin.__setstate__(state)
    else:
        vars(twin).update(state)


def shallow(value: Any) -> object:  # noqa: ANN401 — any value
    """`copy.copy`, with the storage of a mirror copied too."""
    kind = type(value)
    if (
        not isinstance(value, _object.Object)
        or hasattr(kind, "__copy__")
        or _reduces(kind)
        or not (held := _held(value))
    ):
        return copy.copy(value)
    if kind in _unchanging():
        return value
    copies = {name: _shared(value, name, native) for name, native in held.items()}
    if _itself(value, held, copies):
        return value
    twin = object.__new__(kind)
    _filled(value, twin, held, copies)
    _set(twin, _state(value))
    return twin


def deep(value: Any, memo: dict[int, Any]) -> object:  # noqa: ANN401 — any object of POOP's
    """`copy.deepcopy` of an object, asking `twin` for what `value` was asked."""
    kind = type(value)
    if kind in _unchanging() and kind is not Slice and kind is not FrozenDict:
        return value
    if _reduces(kind) or not (held := _held(value)):
        pieces = value.__reduce_ex__(4)
        if isinstance(pieces, str):
            return value
        return cast("Any", copy)._reconstruct(value, memo, *pieces)
    twin = object.__new__(kind)
    # Before what it holds, which may hold it.
    memo[id(value)] = twin
    if kind.__name__ in _WALKS:
        held["_iter"] = list(_walked(value))
    copies = {name: copy.deepcopy(native, memo) for name, native in held.items()}
    if kind.__name__ in _WALKS:
        copies["_iter"] = iter(copies["_iter"])
    if _itself(value, held, copies):
        memo[id(value)] = value
        return value
    _filled(value, twin, held, copies)
    _set(twin, copy.deepcopy(_state(value), memo))
    return twin
