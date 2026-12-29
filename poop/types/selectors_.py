"""`Selectors`, the injected class that mirrors Python's `selectors` module.

Each selector holds Python's own, which is handed the program's objects and
keeps them as they are, so a key's `fileobj` and `data` are the very objects
that were registered. Only the descriptor is read here, off what a POOP
program registers: an `int`, a `File`, a `socket` or whatever answers `fileno`
(`doc/adr/0352-selectors-mirrors-python-s-selectors-module.md`).
"""

import abc
import selectors
from collections.abc import Iterator, Mapping
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, cast, final

from poop.types import mirrors
from poop.types._bridge import to_poop, to_python
from poop.types._hooked import begun, crossing, past
from poop.types._iterable_mixin import _IterableMixin
from poop.types._mapping import _MappingMixin
from poop.types._network import refuse_instances
from poop.types._os_bridge import reworded
from poop.types._raised import reraise_programs_own
from poop.types._unequal import written_by_program
from poop.types._unwrap import _is_absent
from poop.types.abc_ import ABC
from poop.types.boolean import false, to_boolean
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.mapping_proxy import entries_of
from poop.types.named_tuple import namedtuple
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import answer
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.dict_items import DictItems
    from poop.types.dict_key_iterator import DictKeyIterator
    from poop.types.dict_keys import DictKeys
    from poop.types.dict_values import DictValues
    from poop.types.none import NoneClass


SelectorKey: Any = namedtuple(Str("SelectorKey"), Str("fileobj fd events data"))


def _descriptor(fileobj: Any) -> int:  # noqa: ANN401 — whatever a program registers
    """Python's `_fileobj_to_fd`, read off a POOP object."""
    fd = to_python(fileobj)
    if not isinstance(fd, int):
        try:
            asked = fileobj._file if isinstance(fileobj, File) else fileobj
            fd = int(cast("Any", to_python(asked.fileno())))
        except (AttributeError, TypeError, ValueError) as exc:
            reraise_programs_own(exc)
            raise mirrors.ValueError(f"Invalid file object: {fileobj!r}") from None
    if fd < 0:
        raise mirrors.ValueError(f"Invalid file descriptor: {fd}")
    return fd


def _lookup(native: Any, fileobj: object) -> int:  # noqa: ANN401 — a native selector
    """What Python's selector sends itself to find a descriptor.

    An object that lost its descriptor since it was registered, as a socket
    that was closed, is found by identity, as Python finds it.
    """
    try:
        return _descriptor(fileobj)
    except ValueError:
        for key in native._fd_to_key.values():
            if key.fileobj is fileobj:
                return key.fd
        raise


def _key(value: Any) -> Any:  # noqa: ANN401 — a key of Python's, or the program's own answer
    if not isinstance(value, selectors.SelectorKey):
        return value
    return SelectorKey(value.fileobj, Int(value.fd), to_poop(value.events), value.data)


def _asked(name: str, fn: Callable[..., Any], *args: object) -> Any:  # noqa: ANN401 — the native's answer
    """`fn`'s answer, its failures raised as their mirrors."""
    try:
        return answer(fn, *args)
    except KeyError as exc:
        reraise_programs_own(exc)
        raise mirrors.KeyError(*exc.args) from None
    except TypeError as exc:
        reraise_programs_own(exc)
        sent = tuple(to_poop(arg) for arg in args if arg is not none)
        raise mirrors.TypeError(
            reworded(name, exc, sent, {}, owner="Selectors")
        ) from None


# --- what `get_map` answers --------------------------------------------------


class _ByFile(Mapping[Any, Any]):
    """Python's live mapping of a selector's keys, its answers POOP's."""

    __slots__ = ("_native",)

    def __init__(self, native: Mapping[Any, selectors.SelectorKey]) -> None:
        self._native = native

    def __getitem__(self, fileobj: object) -> object:
        return _key(self._native[fileobj])

    def __iter__(self) -> Iterator[Int]:
        return map(Int, self._native)

    def __len__(self) -> int:
        return len(self._native)


class _Registered(_MappingMixin, name="dict"):
    """What the views of a `SelectorMapping` read."""

    __slots__ = ("_data",)

    def __init__(self, data: Any) -> None:  # noqa: ANN401 — a mapping read as a dict
        self._data = data


@final
class SelectorMapping(_IterableMixin[Object], Object, name="SelectorMapping"):
    """What is registered: a file, or its descriptor, to its key. Read-only and live."""

    __slots__ = (
        "__weakref__",
        "_registered",
    )
    # A `dict` compared with one asks it back, as Python's `Mapping` is asked.
    _compares: ClassVar[bool] = True
    __hash__ = None

    _registered: _Registered

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "SelectorMapping has no constructor — a selector's get_map answers it"
        )

    @classmethod
    def _of(cls, native: Mapping[Any, selectors.SelectorKey]) -> Self:
        made = object.__new__(cls)
        made._registered = _Registered(_ByFile(native))
        return made

    def at(self, fileobj: object) -> Object:
        return _asked("at", self._registered._data.__getitem__, fileobj)

    def get(self, fileobj: object, default: object = none) -> object:
        return _asked("get", self._registered._data.get, fileobj, default)

    def includes(self, fileobj: object) -> Boolean:
        return to_boolean(fileobj in self)

    def keys(self) -> DictKeys:
        return self._registered.keys()

    def values(self) -> DictValues:
        return self._registered.values()

    def items(self) -> DictItems:
        return self._registered.items()

    def len(self) -> Int:
        return Int(len(self))

    def iter(self) -> DictKeyIterator:
        return self._registered.iter()

    def __contains__(self, fileobj: object) -> bool:
        return _asked("includes", self._registered._data.__contains__, fileobj)

    def __iter__(self) -> Iterator[Object]:
        return iter(self._registered)

    def __len__(self) -> int:
        return len(self._registered)

    def __eq__(self, other: object) -> Boolean:
        entries = entries_of(other)
        if entries is None:
            # Not `unequal`: two that ask each other back leave Python a `bool`.
            return NotImplemented if written_by_program(other, "__eq__") else false
        return to_boolean(dict(self._registered._data) == dict(entries))

    def __str__(self) -> str:
        return f"<selectors._SelectorMapping object at {id(self):#x}>"


# --- the selectors -----------------------------------------------------------


class BaseSelector(ABC, name="BaseSelector"):
    """What every selector answers, and a program's own may extend."""

    __slots__ = ("__weakref__",)

    @abc.abstractmethod
    def register(self, fileobj: object, events: object, data: object = none) -> object:
        raise mirrors.NotImplementedError

    @abc.abstractmethod
    def unregister(self, fileobj: object) -> object:
        raise mirrors.NotImplementedError

    def modify(self, fileobj: object, events: object, data: object = none) -> object:
        self.unregister(fileobj)
        return self.register(fileobj, events, data)

    @abc.abstractmethod
    def select(self, timeout: object = none) -> object:
        raise mirrors.NotImplementedError

    def close(self) -> NoneClass:
        return none

    def get_key(self, fileobj: object) -> object:
        """The key of a file that is registered."""
        mapping: Any = self.get_map()
        if _is_absent(mapping):
            raise mirrors.RuntimeError("Selector is closed")
        try:
            return mapping.at(fileobj)
        except KeyError as exc:
            reraise_programs_own(exc)
            raise mirrors.KeyError(f"{fileobj!r} is not registered") from None

    @abc.abstractmethod
    def get_map(self) -> object:
        raise mirrors.NotImplementedError

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()


def _as_answered(value: object) -> object:
    return value


# What a selector asks itself for as it modifies a file.
_HOOKS = {
    name: crossing(name, sent=_as_answered) for name in ("register", "unregister")
}


class _Selector(BaseSelector, name="BaseSelectorImpl"):
    """A selector over Python's own of the same name."""

    __slots__ = ("_map", "_native")

    _native_class: ClassVar[type]
    _native: Any
    _map: SelectorMapping

    def __init__(self) -> None:
        _asked(type(self).__name__, begun(self, self._native_class, _HOOKS))
        self._map = SelectorMapping._of(self._native.get_map())

    def register(self, fileobj: object, events: object, data: object = none) -> object:
        sent = past(self._native).register
        return _key(_asked("register", sent, fileobj, to_python(events), data))

    def unregister(self, fileobj: object) -> object:
        return _key(_asked("unregister", past(self._native).unregister, fileobj))

    def modify(self, fileobj: object, events: object, data: object = none) -> object:
        sent = past(self._native).modify
        return _key(_asked("modify", sent, fileobj, to_python(events), data))

    def select(self, timeout: object = none) -> List:
        ready = _asked("select", past(self._native).select, to_python(timeout))
        return List(*(Tuple(_key(key), Int(events)) for key, events in ready))

    def close(self) -> NoneClass:
        _asked("close", past(self._native).close)
        return none

    def get_map(self) -> object:
        return none if past(self._native).get_map() is None else self._map


def _fileno(self: _Selector) -> Int:
    """The descriptor the selector itself waits on."""
    return Int(_asked("fileno", self._native.fileno))


def _selector(name: str) -> type[_Selector]:
    """The POOP class of Python's selector `name`."""
    python_s = getattr(selectors, name)
    namespace: dict[str, object] = {
        "__slots__": (),
        "__module__": __name__,
        "__doc__": python_s.__doc__,
        "_native_class": type(name, (python_s,), {"_fileobj_lookup": _lookup}),
    }
    if hasattr(python_s, "fileno"):
        namespace["fileno"] = _fileno
    made: Any = type(_Selector)(name, (_Selector,), namespace, name=name)
    return made


# The ones this system has, as Python's module holds them.
_SELECTORS = {
    name: _selector(name)
    for name in (
        "SelectSelector",
        "PollSelector",
        "EpollSelector",
        "DevpollSelector",
        "KqueueSelector",
    )
    if hasattr(selectors, name)
}


@final
class Selectors(Object, name="Selectors"):
    """Python's `selectors`, as a class: `Selectors.DefaultSelector()`.

    `tests/test_types/test_selectors.py` holds the class to the names it
    mirrors.
    """

    __slots__ = ()

    EVENT_READ = Int(selectors.EVENT_READ)
    EVENT_WRITE = Int(selectors.EVENT_WRITE)
    BaseSelector = BaseSelector
    SelectorKey = SelectorKey
    DefaultSelector = _SELECTORS[selectors.DefaultSelector.__name__]

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        refuse_instances("Selectors", "Selectors.DefaultSelector()")

    locals().update(_SELECTORS)
