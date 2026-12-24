"""The slots `copy` and `pickle` call, between Python's values and a program's.

`copy.deepcopy` hands `__deepcopy__` its memo, `copy.copy` hands `__setstate__`
the attributes and reads what `__getstate__` and `__reduce__` answer, all as
Python's own values. A program's class writes these methods in POOP's, so each
is adapted where its class is built
(`doc/adr/0307-a-program-s-copy-and-template-hooks-are-handed-poop-values.md`).
"""

from collections.abc import Iterable, MutableMapping
from functools import wraps
from typing import TYPE_CHECKING, Any, cast, override

from poop.types import mirrors
lazy from poop.types._bridge import to_poop, to_python
lazy from poop.types._raw import _faithful
lazy from poop.types.dict import Dict
lazy from poop.types.none import none
lazy from poop.types.string import Str
lazy from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from poop.types.object import Object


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
