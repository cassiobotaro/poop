"""`Weakref`, the injected class that mirrors Python's `weakref` module (ADR 258).

A reference, a weak mapping, a weak set and a finalizer each wrap Python's
own, so what the garbage collector does to a program's objects is what it does
in Python: an instance of a program's class can be referenced weakly, and an
`int`, a `str`, a `list` or a `dict` cannot, as in Python. A proxy is Python's
own `weakref.proxy`: it forwards every message to its object and raises
`ReferenceError` once the object is gone.

A block a program hands as a callback is sent the program's reference, not
the native one, and a reference the program builds is the one
`getweakrefs` answers.
"""

import weakref
from collections.abc import Iterable
from types import MethodType
from typing import TYPE_CHECKING, Any, ClassVar, Self, cast

from poop.types import mirrors
from poop.types._iterable_mixin import _IterableMixin
from poop.types._mapping import _MappingMixin, compared
from poop.types._message import article
from poop.types._network import refuse_instances
from poop.types._raised import reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._unequal import programs_own, unequal
from poop.types._unwrap import _is_absent
from poop.types.block import Block, _as_block
from poop.types.boolean import to_boolean
from poop.types.dict import Dict
from poop.types.int import Int
from poop.types.list import List
from poop.types.mapping_proxy import _mapping_data
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping, MutableMapping

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass


def _weakly[T](make: Callable[[], T]) -> T:
    """`make()`, with Python's refusal of an object no weak reference reaches
    raised as POOP's `TypeError`."""
    try:
        return make()
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(str(exc)) from None


def _a_block(callback: object, message: str) -> Callable[..., object] | None:
    if _is_absent(callback):
        return None
    if not callable(callback):
        raise mirrors.TypeError(
            f"#{message}'s callback is a block, got {article(type(callback).__name__)}"
        )
    return callback


# The program's reference for each native one it built, so a callback and
# `getweakrefs` hand back the reference the program holds.
_HELD: weakref.WeakValueDictionary[int, ReferenceType] = weakref.WeakValueDictionary()


def _telling(
    made: ReferenceType, block: Callable[..., object]
) -> Callable[[object], None]:
    """The native callback: `block` sent `made`, while the program holds it.

    Held weakly, so the program's reference goes when the program drops it
    and its block is never sent, as Python's reference behaves.
    """
    held = weakref.ref(made)

    def told(_native: object) -> None:
        mine = held()
        if mine is not None:
            block(mine)

    return told


class ReferenceType(Object, name="ReferenceType"):
    """`Weakref.ref(obj)`, Python's `weakref.ref`: called, it answers its
    object, or `None` once the object is gone."""

    __slots__ = ("__weakref__", "_native")
    _native: weakref.ReferenceType[Any]
    _maker: ClassVar[Callable[..., weakref.ReferenceType[Any]]] = weakref.ref

    def __new__(
        cls, obj: object, callback: object = None, /, *_args: object, **_kwargs: object
    ) -> Self:
        # A subclass's `__init__` may take more, as Python's documented
        # subclass does; they are its own, so `_args` and `_kwargs` go unread.
        block = _a_block(callback, "ref")
        if cls._maker is weakref.WeakMethod and isinstance(obj, Block):
            # A message read off an object comes as a block over Python's
            # bound method, which is what `WeakMethod` references.
            obj = obj._fn
        made = object.__new__(cls)
        made._native = _weakly(
            lambda: cls._maker(obj, None if block is None else _telling(made, block))
        )
        _HELD[id(made._native)] = made
        return made

    def __init__(self, /, *_args: object, **_kwargs: object) -> None:
        """Built in `__new__`; a subclass's `__init__` keeps its own fields."""

    @classmethod
    def _of(cls, native: weakref.ReferenceType[Any]) -> ReferenceType:
        held = _HELD.get(id(native))
        if held is not None and held._native is native:
            return held
        made = object.__new__(ReferenceType)
        made._native = native
        _HELD[id(native)] = made
        return made

    def __call__(self) -> object:
        answer = self._native()
        if answer is None:
            return none
        return _as_block(answer) if isinstance(answer, MethodType) else answer

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, ReferenceType):
            return unequal(other)
        return to_boolean(self._native == other._native)

    def __hash__(self) -> int:
        try:
            return hash(self._native)
        except TypeError as exc:
            reraise_programs_own(exc)
            raise mirrors.TypeError(
                "a reference whose object is gone has no hash, unless it was "
                "hashed while the object lived"
            ) from None

    def __str__(self) -> str:
        return repr(self._native)


class WeakMethod(ReferenceType, name="WeakMethod"):
    """`Weakref.WeakMethod(obj.message)`: a reference to a bound message that
    lives as long as its receiver does, as Python's does."""

    __slots__ = ()
    _maker = weakref.WeakMethod


class _WeakMapping(_MappingMixin, name="WeakMapping"):
    """A mapping over Python's own weak dictionary, held in `_data`."""

    __slots__ = ("__weakref__", "_data")
    __hash__ = None
    _data: MutableMapping[Object, Object]  # ty: ignore[incompatible-attribute-override] — Python's weak dict, read as a mapping
    _native_class: ClassVar[Callable[[], MutableMapping[Any, Any]]]

    def __init__(self, other: object = None, /, **pairs: object) -> None:
        self._data = self._native_class()
        self.update(other, **pairs)

    @classmethod
    def _wrapping(cls, data: dict[Object, Object]) -> Self:
        made = cls()
        made.update(Dict._wrapping(data))
        return made

    def at_put(self, key: Object, val: Object) -> Self:
        self._store(key, val)
        return self

    def _store(self, key: object, val: object) -> None:
        """Keep an entry as Python's `update` and `setdefault` do, past `at_put`."""
        _weakly(lambda: cast("Any", self._data).__setitem__(key, val))

    def _names(self, pairs: Mapping[str, object]) -> None:  # noqa: ARG002 — the other kind stores them
        """`update`'s keywords, which only a mapping with weak values can hold."""
        raise mirrors.TypeError(
            f"{type(self).__name__}#update takes no keywords: a weak "
            "mapping's keys are objects, not names"
        )

    def update(self, other: object = None, /, **pairs: object) -> NoneClass:
        data = _mapping_data(other)
        if data is not None:
            for key, value in dict(data).items():
                self._store(key, value)
        elif not _is_absent(other):
            for pair in _elements(other, f"{type(self).__name__}#update"):
                self._store(*_a_pair(pair, type(self).__name__))
        if pairs:
            self._names(pairs)
        return none

    def clear(self) -> NoneClass:
        if programs_own(type(self), "popitem"):
            # Python's takes the entries out one at a time.
            while True:
                try:
                    self.popitem()
                except KeyError:
                    break
        self._data.clear()
        return none

    def copy(self) -> _WeakMapping:
        # Plain, as Python's is, whatever class the program extends it with.
        made = next(k for k in type(self).__mro__ if k.__module__ == "builtins")()
        made._data = cast("Any", self._data).copy()
        return made

    def pop(self, key: Object, default: object = MISSING) -> object:
        if default is MISSING:
            if key not in self._data:
                raise mirrors.KeyError(key)
            return self._data.pop(key)
        return self._data.pop(key, default)

    def popitem(self) -> Tuple:
        try:
            key, value = self._data.popitem()
        except KeyError as exc:
            reraise_programs_own(exc)
            raise mirrors.KeyError(
                f"{type(self).__name__}#popitem: the mapping is empty"
            ) from None
        return Tuple(key, value)

    def setdefault(self, key: Object, default: Object = none) -> Object:
        if key in self._data:
            return self._data[key]
        self._store(key, default)
        return default

    def __ior__(self, other: object) -> Self:
        self.update(other)
        return self

    def __or__(self, other: object) -> _WeakMapping:
        made = self.copy()
        made.update(other)
        return made

    def _entries(self) -> object:
        return compared(self, super()._entries())

    def __str__(self) -> str:
        return f"<{type(self).__name__} at {id(self):#x}>"


class WeakKeyDictionary(_WeakMapping, name="WeakKeyDictionary"):
    """A mapping whose entry goes when its key is gone."""

    __slots__ = ()
    _native_class = weakref.WeakKeyDictionary

    def keyrefs(self) -> List:
        data: Any = self._data
        return List(*(ReferenceType._of(ref) for ref in data.keyrefs()))


class WeakValueDictionary(_WeakMapping, name="WeakValueDictionary"):
    """A mapping whose entry goes when its value is gone."""

    __slots__ = ()
    _native_class = weakref.WeakValueDictionary

    def _names(self, pairs: Mapping[str, object]) -> None:
        for name, value in pairs.items():
            self._store(Str(name), value)

    def valuerefs(self) -> List:
        data: Any = self._data
        return List(*(ReferenceType._of(ref) for ref in data.valuerefs()))


class WeakSet(_IterableMixin[Object], Object, name="WeakSet"):
    """A set whose element goes when it is gone."""

    __slots__ = ("__weakref__", "_data")
    __hash__ = None
    _data: weakref.WeakSet[Any]

    def __init__(self, items: object = None, /) -> None:
        self._data = weakref.WeakSet()
        if not _is_absent(items):
            self.update(items)

    def add(self, item: object) -> NoneClass:
        _weakly(lambda: self._data.add(item))
        return none

    def update(self, *others: object) -> NoneClass:
        for other in others:
            for item in _elements(other):
                self.add(item)
        return none

    def discard(self, item: object) -> NoneClass:
        self._data.discard(item)
        return none

    def remove(self, item: object) -> NoneClass:
        if item not in self._data:
            raise mirrors.KeyError(item)
        self._data.remove(item)
        return none

    def pop(self) -> object:
        try:
            return self._data.pop()
        except KeyError as exc:
            reraise_programs_own(exc)
            raise mirrors.KeyError("WeakSet#pop: the set is empty") from None

    def clear(self) -> NoneClass:
        self._data.clear()
        return none

    def copy(self) -> Self:
        return type(self)(self)

    def len(self) -> Int:
        return Int(len(self._data))

    def __len__(self) -> int:
        return len(self._data)

    def __iter__(self) -> Iterator[Object]:
        return iter(list(self._data))

    def __contains__(self, item: object) -> bool:
        # Python's own answers `False` for what no weak reference reaches.
        return item in self._data

    def includes(self, item: object) -> Boolean:
        return to_boolean(item in self)

    def _without(self, name: str, other: object) -> Self:
        # Python changes a copy, whose elements came through `add`.
        made = self.copy()
        getattr(made._data, name)(weakref.WeakSet(_elements(other)))
        return made

    # What Python's change in place.

    def difference_update(self, other: object) -> NoneClass:
        for item in _elements(other):
            self._data.discard(item)
        return none

    def intersection_update(self, other: object) -> NoneClass:
        kept = [item for item in _elements(other) if item in self]
        self._data.intersection_update(kept)
        return none

    def symmetric_difference_update(self, other: object) -> NoneClass:
        items = _elements(other)
        _weakly(lambda: self._data.symmetric_difference_update(items))
        return none

    def __ior__(self, other: object) -> Self:
        self.update(other)
        return self

    def __iand__(self, other: object) -> Self:
        self.intersection_update(other)
        return self

    def __isub__(self, other: object) -> Self:
        self.difference_update(other)
        return self

    def __ixor__(self, other: object) -> Self:
        self.symmetric_difference_update(other)
        return self

    def union(self, other: object) -> Self:
        return type(self)(_all(*self, *_elements(other)))

    def intersection(self, other: object) -> Self:
        return type(self)(_all(*(item for item in _elements(other) if item in self)))

    def difference(self, other: object) -> Self:
        return self._without("difference_update", other)

    def symmetric_difference(self, other: object) -> Self:
        return self._without("symmetric_difference_update", other)

    def issubset(self, other: object) -> Boolean:
        return to_boolean(self._data.issubset(weakref.WeakSet(_elements(other))))

    def issuperset(self, other: object) -> Boolean:
        return to_boolean(self._data.issuperset(weakref.WeakSet(_elements(other))))

    def isdisjoint(self, other: object) -> Boolean:
        return to_boolean(self._data.isdisjoint(_elements(other)))

    def __or__(self, other: object) -> Self:
        return self.union(other)

    def __and__(self, other: object) -> Self:
        return self.intersection(other)

    def __sub__(self, other: object) -> Self:
        return self.difference(other)

    def __xor__(self, other: object) -> Self:
        return self.symmetric_difference(other)

    def __le__(self, other: object) -> Boolean:
        return self.issubset(other)

    def __ge__(self, other: object) -> Boolean:
        return self.issuperset(other)

    def __lt__(self, other: object) -> Boolean:
        return to_boolean(self._data < weakref.WeakSet(_elements(other)))

    def __gt__(self, other: object) -> Boolean:
        return to_boolean(self._data > weakref.WeakSet(_elements(other)))

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, WeakSet):
            return unequal(other)
        return to_boolean(self._data == other._data)

    def __str__(self) -> str:
        return f"<{type(self).__name__} at {id(self):#x}>"


def _all(*elements: Any) -> List:  # noqa: ANN401 — whatever the set holds
    return List(*elements)


def _elements(other: object, who: str = "a WeakSet") -> Iterable[object]:
    if isinstance(other, WeakSet):
        return list(other._data)
    if not isinstance(other, Iterable):
        raise mirrors.TypeError(
            f"{who} is built from a collection, got {article(type(other).__name__)}"
        )
    return list(other)


def _a_pair(pair: object, who: str) -> tuple[Object, Object]:
    items = list(pair) if isinstance(pair, Iterable) else ()
    if len(items) != 2:
        raise mirrors.TypeError(
            f"{who}#update takes pairs of a key and a value, got "
            f"{article(type(pair).__name__)}"
        )
    return cast("Object", items[0]), cast("Object", items[1])


class finalize(Object, name="finalize"):  # noqa: N801 — Python's own name
    """`Weakref.finalize(obj, block, *args)`: sends the block once, when the
    object is gone, when the program calls it, or at exit."""

    __slots__ = ("__weakref__", "_native")
    _native: weakref.finalize[..., Any]

    def __init__(
        self, obj: object, func: object, /, *args: object, **kwargs: object
    ) -> None:
        block = _a_block(func, "finalize")
        if block is None:
            raise mirrors.TypeError("#finalize's callback is a block, got None")
        self._native = _weakly(lambda: weakref.finalize(obj, block, *args, **kwargs))

    def __call__(self) -> object:
        answer = self._native()
        return none if answer is None else answer

    def detach(self) -> object:
        return _described(self._native.detach())

    def peek(self) -> object:
        return _described(self._native.peek())

    @property
    def alive(self) -> Boolean:
        return to_boolean(self._native.alive)

    @property
    def atexit(self) -> Boolean:
        return to_boolean(self._native.atexit)

    @atexit.setter
    def atexit(self, value: object) -> None:
        self._native.atexit = bool(value)

    def __str__(self) -> str:
        return repr(self._native).replace("weakref.finalize", "finalize")


def _described(held: tuple[Any, ...] | None) -> object:
    if held is None:
        return none
    obj, func, args, kwargs = held
    return Tuple(obj, func, Tuple(*args), Dict._wrapping(dict(kwargs)))


def _proxy(obj: object, callback: object = None) -> object:
    block = _a_block(callback, "proxy")
    if block is None:
        return _weakly(lambda: weakref.proxy(obj))
    made: list[object] = []

    def told(_native: object) -> None:
        # Python calls it only once the proxy exists and its object is gone.
        block(made[0])

    native = _weakly(lambda: weakref.proxy(obj, told))
    made.append(native)
    return native


class Weakref(Object, name="Weakref"):
    """Python's `weakref` module, as a class with no instances."""

    __slots__ = ()

    ref = ReferenceType
    ReferenceType = ReferenceType
    WeakMethod = WeakMethod
    WeakKeyDictionary = WeakKeyDictionary
    WeakValueDictionary = WeakValueDictionary
    WeakSet = WeakSet
    finalize = finalize
    ProxyType = weakref.ProxyType
    CallableProxyType = weakref.CallableProxyType
    ProxyTypes = Tuple(weakref.ProxyType, weakref.CallableProxyType)  # ty: ignore[invalid-argument-type] — classes, as in Python

    def __new__(cls) -> Self:
        refuse_instances("Weakref", "Weakref.ref(obj)")

    @staticmethod
    def proxy(obj: object, callback: object = None) -> object:
        return _proxy(obj, callback)

    @staticmethod
    def getweakrefcount(obj: object) -> Int:
        return Int(weakref.getweakrefcount(obj))

    @staticmethod
    def getweakrefs(obj: object) -> List:
        return List(
            *(
                ReferenceType._of(ref) if isinstance(ref, weakref.ref) else ref
                for ref in weakref.getweakrefs(obj)
            )
        )
