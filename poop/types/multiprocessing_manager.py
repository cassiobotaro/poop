"""`Multiprocessing.Manager`: a server process that holds values its proxies share.

Python's `SyncManager` forks a server that holds each managed object, and
hands the program a proxy that sends every method call to the server over a
connection, the arguments and the answer pickled. POOP runs Python's own
manager machinery — the forked server, a thread for each connection, a
connection for each thread of each process — and puts a POOP value on each
end: the server holds a POOP `List`, `Dict`, `Queue` or lock, and each proxy
sends it a message with the arguments written by POOP's `Pickle`, as a
`Queue` writes them (`doc/adr/0250-a-manager-holds-poop-values-in-a-forked-server.md`).

A block does not pickle, so a message that takes one cannot run on the
server. A proxy runs such a message on a copy of the value instead, as
Python's `for x in proxy` reads the value through the proxy; a message that
would change the value that way is refused, as Python refuses a function it
cannot pickle.
"""

import multiprocessing
import multiprocessing.managers
import multiprocessing.process
import operator
import threading
import time
from typing import TYPE_CHECKING, Any, Never, Self, cast

from poop.types import mirrors
from poop.types._argument import a_block
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types.block import Block
from poop.types.multiprocessing_pool import _carried, _raised
from poop.types.none import none
from poop.types.object import Object
from poop.types.pickle_ import PicklingError, dumped, loaded
from poop.types.string import Str
from poop.types.threading_ import a_timeout

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass


# --- the server's side -------------------------------------------------------


class _Held:
    """What the server holds for one proxy: the POOP value, built on first message."""

    __slots__ = ("build", "obj")

    def __init__(self, build: Callable[..., object]) -> None:
        self.build = build
        self.obj: object = None

    def send(
        self, op: str, args: tuple[Any, ...], kw: dict[str, Any]
    ) -> tuple[bool, bytes | None]:
        """Send `op` to the held value; answer whether it answered, and what.

        The answer is written by POOP's `Pickle`, and a raised error by the
        pool's carrier, which a fork lets the program raise again as itself.
        A message that answers the held value itself answers `None`, which
        the proxy answers as itself.
        """
        try:
            values = [_unpacked(a) for a in args]
            named = {k: _unpacked(v) for k, v in kw.items()}
            if op == "__build__":
                self.obj = self.build(*values, **named)
                return True, dumped(none)
            if op in {"__snapshot__", "__str__"}:
                whole = op == "__snapshot__"
                return True, dumped(self.obj if whole else Str(str(self.obj)))
            answer = getattr(self.obj, op)(*values, **named)
            if answer is self.obj:
                return True, None
            if answer is NotImplemented:
                return True, _DECLINED
            return True, _written(answer)
        except Exception as exc:  # noqa: BLE001 — every error goes back to the proxy
            return False, _carried(exc)


# What goes back for an operator the held value does not take: no pickle is
# empty.
_DECLINED = b""


def _written(answer: object) -> bytes:
    """`answer` written to go back; a view or iterator goes back as a `list`.

    Python's `DictProxy.keys()` answers a list, as a view does not pickle.
    """
    try:
        return dumped(answer)
    except PicklingError as exc:
        reraise_programs_own(exc)
        try:
            items = list(answer)  # ty: ignore[invalid-argument-type]
        except TypeError as caught:
            reraise_programs_own(caught)
            raise PicklingError(
                f"cannot pickle {article(type(answer).__name__)} — a manager answers "
                "what Pickle writes"
            ) from None
        from poop.types.list import List  # noqa: PLC0415 — circular

        return dumped(List(*items))


def _unpacked(packed: tuple[str, Any]) -> object:
    """One argument as the server holds it: a value, or the value another proxy names."""
    kind, payload = packed
    if kind == "v":
        return loaded(payload)
    if kind == "n":
        return _named(payload)
    server: Any = getattr(multiprocessing.process.current_process(), "_manager_server")  # noqa: B009 — set by the server it runs in
    return server.id_to_obj[payload][0].obj


def _named(path: str) -> Any:  # noqa: ANN401 — a class or a block
    """What a program finds under `path`: `Operator.neg`, or `_poop_str_cls`."""
    from poop.transformers import DEFAULT_NAMESPACE, _injected  # noqa: PLC0415 — circular

    first, *rest = path.split(".")
    found = getattr(_injected, first, None) or DEFAULT_NAMESPACE.get(first)
    for name in rest:
        found = getattr(found, name, None)
    return found


def _reference(value: object) -> str | None:
    """The name a class or a function of POOP's is found again by.

    The server is a fork, so it finds the same one there: `l.sort(key=str)`
    runs on it, as Python's does. `None` for what a program writes.
    """
    own = getattr(value, "_fn", value)
    name = getattr(own, "__qualname__", None)
    if name is None:
        return None
    # `str` in a program is the class that converts, under a name of its own.
    for path in (name, f"_poop_{name}_cls"):
        found = _named(path)
        if found is not None and getattr(found, "_fn", found) is own:
            return path
    return None


def _cell(typecode: object, value: object, lock: object = True) -> object:  # noqa: ARG001 — Python's managed Value ignores its lock
    return Cell(typecode, value)


def _array(typecode: object, sequence: object, lock: object = True) -> object:  # noqa: ARG001 — as `_cell`
    from poop.types.array_ import Array  # noqa: PLC0415 — circular

    return Array(typecode, sequence)  # ty: ignore[invalid-argument-type]


def _namespace(**fields: object) -> object:
    from poop.transformers.dict import _poop_dict_from_kwargs  # noqa: PLC0415 — circular

    return _poop_dict_from_kwargs(fields)  # ty: ignore[invalid-argument-type]


def _builders() -> dict[str, Callable[..., object]]:
    """Each typeid Python's `SyncManager` registers, to the POOP value it holds."""
    from poop.transformers.dict import _poop_dict_from  # noqa: PLC0415 — circular
    from poop.transformers.list import _poop_list_from  # noqa: PLC0415 — circular
    from poop.transformers.set import _poop_set_from  # noqa: PLC0415 — circular
    from poop.types import queue_, threading_  # noqa: PLC0415 — circular

    return {
        "list": lambda sequence=(): _poop_list_from(sequence),
        "dict": _poop_dict_from,
        "set": lambda sequence=(): _poop_set_from(sequence),
        "Namespace": _namespace,
        "Value": _cell,
        "Array": _array,
        "Lock": threading_.Lock,
        "RLock": threading_.RLock,
        "Semaphore": threading_.Semaphore,
        "BoundedSemaphore": threading_.BoundedSemaphore,
        "Condition": threading_.Condition,
        "Event": threading_.Event,
        "Barrier": threading_.Barrier,
        "Queue": queue_.Queue,
        "JoinableQueue": queue_.Queue,
    }


class Cell(Object, name="Value"):
    """What a managed `Value` holds: one value and the typecode it was built with.

    Python's `managers.Value` keeps the typecode only to print it; the value
    is any value, as here.
    """

    __slots__ = ("_typecode", "_value")

    def __init__(self, typecode: object, value: object) -> None:
        self._typecode = typecode
        self._value = value

    def get(self) -> object:
        return self._value

    def set(self, value: object) -> NoneClass:
        self._value = value
        return none

    def __str__(self) -> str:
        return f"Value({self._typecode!r}, {self._value!r})"


class _Server(multiprocessing.managers.BaseManager):
    """Python's manager, with one typeid for each value `SyncManager` holds."""


# The server process is named for its manager's class, `SyncManager-1`, as Python's is.
_Server.__name__ = "SyncManager"


class _Wire(multiprocessing.managers.BaseProxy):
    """Python's proxy, carrying a POOP message to the held value."""

    _exposed_ = ("send",)

    def send(
        self, op: str, args: tuple[Any, ...], kw: dict[str, Any]
    ) -> tuple[bool, bytes | None]:
        return cast(
            "tuple[bool, bytes | None]", self._callmethod("send", (op, args, kw))
        )


def _register() -> None:
    for typeid, build in _builders().items():
        _Server.register(
            typeid,
            callable=lambda build=build: _Held(build),
            proxytype=_Wire,
        )


# --- the program's side ------------------------------------------------------


def _across[R](fn: Callable[[], R]) -> R:
    """`fn`'s answer, with a lost connection to the server raised as its mirror."""
    try:
        return fn()
    except EOFError as exc:
        reraise_programs_own(exc)
        raise mirrors.EOFError(*exc.args) from None
    except OSError as exc:
        reraise_programs_own(exc)
        from poop.types.path_ import _mirrored  # noqa: PLC0415 — circular

        raise _mirrored(exc) from None
    except multiprocessing.ProcessError as exc:
        reraise_programs_own(exc)
        from poop.types.multiprocessing_ import ProcessError  # noqa: PLC0415 — circular

        raise ProcessError(*exc.args) from None


def _packed(value: object, *, building: bool, by_name: bool = False) -> tuple[str, Any]:
    """`value` as it crosses: written by POOP's `Pickle`, or as the proxy it is.

    A proxy is sent as the server's name for its value, so `Condition(lock)`
    builds the condition on the very lock another proxy holds, as in Python.
    Only a value being built takes one: a proxy stored inside a managed list
    would come back as a copy, which is not what Python's answers. `by_name`
    writes a block or a class of POOP's as where it is found, and any other as
    `"?"`.
    """
    if by_name and isinstance(value, (Block, type)):
        found = _reference(value)
        return ("?", None) if found is None else ("n", found)
    if isinstance(value, BaseProxy):
        if not building:
            raise PicklingError(
                f"a {value.class_name()} is sent to a manager only to build a value on it"
            )
        return ("p", value._wire._token.id)
    if isinstance(value, Block):
        raise PicklingError("a block does not pickle")
    return ("v", dumped(value))


class BaseProxy(Object, name="BaseProxy"):
    """A value the manager's server holds, reached by sending it messages.

    Every message the held value understands is sent to the server, its
    arguments and answer pickled. A message that takes a block runs on a copy
    of the value, and is refused if it would change it.
    """

    __slots__ = ("__weakref__", "_kind", "_typeid", "_wire")

    _DATA = False

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            f"{cls.__name__} has no constructor — a manager's messages answer them"
        )

    @classmethod
    def _of(cls, wire: _Wire, typeid: str, kind: type) -> BaseProxy:
        proxy = object.__new__(cls)
        object.__setattr__(proxy, "_wire", wire)
        object.__setattr__(proxy, "_typeid", typeid)
        object.__setattr__(proxy, "_kind", kind)
        return proxy

    def _call(self, op: str, args: tuple[Any, ...], kw: dict[str, Any]) -> object:
        ok, data = _across(lambda: self._wire.send(op, args, kw))
        if not ok:
            raise _raised(cast("bytes", data))
        if data == _DECLINED:
            return NotImplemented
        return self if data is None else loaded(data)

    def _sent(self, op: str, args: tuple[object, ...], kw: dict[str, object]) -> object:
        try:
            packed = tuple(_packed(a, building=False) for a in args)
            named = {k: _packed(v, building=False) for k, v in kw.items()}
        except PicklingError as exc:
            reraise_programs_own(exc)
            if not any(isinstance(a, (Block, type)) for a in (*args, *kw.values())):
                raise
            return self._on_a_copy(op, args, kw)
        return self._call(op, packed, named)

    def _on_a_copy(
        self, op: str, args: tuple[object, ...], kw: dict[str, object]
    ) -> object:
        """`op` with a block or a class, run on a copy of the value.

        One that changes the value runs on the server if the block or the class
        is POOP's, which the server has too, and is refused for the program's.
        """
        copy = self._snapshot()
        before = dumped(copy)
        answer = getattr(copy, op)(*args, **kw)
        try:
            changed = dumped(copy) != before
        except PicklingError as exc:  # the block itself went in
            reraise_programs_own(exc)
            changed = True
        if not changed:
            return answer
        named = {k: _packed(v, building=False, by_name=True) for k, v in kw.items()}
        packed = tuple(_packed(a, building=False, by_name=True) for a in args)
        if any(kind == "?" for kind, _ in (*packed, *named.values())):
            raise PicklingError(
                f"#{op} changes a value its manager holds, and its block does not "
                "pickle to run there"
            )
        return self._call(op, packed, named)

    def _snapshot(self) -> Any:  # noqa: ANN401 — a POOP value of any class
        return self._call("__snapshot__", (), {})

    def __deepcopy__(self, memo: object) -> object:
        # The value itself, as Python's `BaseProxy` answers.
        if self._DATA:
            return self._snapshot()
        raise PicklingError(
            f"cannot copy what {article(type(self).__name__)} stands for"
        )

    def does_not_understand(self, name: Str) -> object:
        raw = str(name)
        if raw.startswith("_") or not any(raw in vars(c) for c in self._kind.__mro__):
            return super().does_not_understand(name)
        return lambda *args, **kw: self._sent(raw, args, kw)

    def print(
        self,
        *,
        end: object = None,
        file: object = None,
        flush: object = None,
    ) -> NoneClass:
        if self._DATA:
            return self._snapshot().print(end=end, file=file, flush=flush)
        return super().print(end=end, file=file, flush=flush)  # ty: ignore[invalid-argument-type]

    def __str__(self) -> str:
        return str(self._call("__str__", (), {}))

    def __len__(self) -> int:
        from poop.types._bridge import to_python  # noqa: PLC0415 — circular

        return int(to_python(self._call("__len__", (), {})))  # ty: ignore[invalid-argument-type]

    def __iter__(self) -> Any:  # noqa: ANN401 — the copy's own iterator
        return iter(self._snapshot())


def _operator(slot: str) -> Any:  # noqa: ANN401 — a method of a proxy's
    """An operator, asked of the held value: `a += b` changes it in place."""

    def ask(self: BaseProxy, other: object) -> object:
        return self._call(slot, (_operand(other),), {})

    ask.__name__ = slot
    return ask


def _reflected(op: Callable[[Any, Any], object]) -> Any:  # noqa: ANN401 — a method of a proxy's
    """An operator another value was asked first, handed a copy of the held one."""

    def ask(self: BaseProxy, other: object) -> object:
        return op(other, self._snapshot())

    return ask


def _operand(other: object) -> tuple[str, Any]:
    if isinstance(other, BaseProxy):
        other = other._snapshot()
    return _packed(other, building=False)


class ListProxy(BaseProxy, name="ListProxy"):
    """A managed `list`."""

    __slots__ = ()
    _DATA = True

    __add__ = _operator("__add__")
    __iadd__ = _operator("__iadd__")
    __mul__ = _operator("__mul__")
    __rmul__ = _reflected(operator.mul)
    __imul__ = _operator("__imul__")


class DictProxy(BaseProxy, name="DictProxy"):
    """A managed `dict`."""

    __slots__ = ()
    _DATA = True

    __or__ = _operator("__or__")
    __ror__ = _reflected(operator.or_)
    __ior__ = _operator("__ior__")

    def _entries(self) -> dict[Object, Object]:
        """What `dict(proxy)` and `{**proxy}` read."""
        return self._snapshot()._data


class SetProxy(BaseProxy, name="SetProxy"):
    """A managed `set`."""

    __slots__ = ()
    _DATA = True

    __and__ = _operator("__and__")
    __rand__ = _reflected(operator.and_)
    __iand__ = _operator("__iand__")
    __or__ = _operator("__or__")
    __ror__ = _reflected(operator.or_)
    __ior__ = _operator("__ior__")
    __sub__ = _operator("__sub__")
    __rsub__ = _reflected(operator.sub)
    __isub__ = _operator("__isub__")
    __xor__ = _operator("__xor__")
    __rxor__ = _reflected(operator.xor)
    __ixor__ = _operator("__ixor__")
    __ge__ = _operator("__ge__")
    __gt__ = _operator("__gt__")
    __le__ = _operator("__le__")
    __lt__ = _operator("__lt__")


class ArrayProxy(BaseProxy, name="ArrayProxy"):
    """A managed `Array`."""

    __slots__ = ()
    _DATA = True


class ValueProxy(BaseProxy, name="ValueProxy"):
    """A managed `Value`: `get`, `set` and `value`, as Python's."""

    __slots__ = ()

    def get(self) -> object:
        return self._call("get", (), {})

    def set(self, value: object) -> NoneClass:
        self._call("set", (_packed(value, building=False),), {})
        return none

    @property
    def value(self) -> object:
        return self.get()

    @value.setter
    def value(self, value: object) -> None:
        self.set(value)


class NamespaceProxy(BaseProxy, name="NamespaceProxy"):
    """A managed `Namespace`: its fields read and written as attributes."""

    __slots__ = ()

    def __getattribute__(self, name: str) -> object:
        # A field is the program's under any name: `format` and `dir` stand in
        # front of the messages every object answers.
        answer = object.__getattribute__(self, name)
        if name.startswith("_") or name == "does_not_understand":
            return answer
        try:
            return self._call("at", (_packed(Str(name), building=False),), {})
        except mirrors.Exception:
            return answer

    def does_not_understand(self, name: Str) -> object:
        raw = str(name)
        if raw.startswith("_"):
            return super().does_not_understand(name)
        try:
            return self._call("at", (_packed(Str(raw), building=False),), {})
        except mirrors.KeyError as exc:
            reraise_programs_own(exc)
            raise mirrors.AttributeError(
                f"'Namespace' object has no attribute '{raw}'"
            ) from None

    def __setattr__(self, name: str, value: object) -> None:
        self._call(
            "at_put",
            (_packed(Str(name), building=False), _packed(value, building=False)),
            {},
        )

    def __delattr__(self, name: str) -> None:
        try:
            self._call("pop", (_packed(Str(name), building=False),), {})
        except mirrors.KeyError as exc:
            reraise_programs_own(exc)
            raise mirrors.AttributeError(
                f"'Namespace' object has no attribute '{name}'"
            ) from None

    def __str__(self) -> str:
        fields: Any = self._snapshot()
        inside = ", ".join(f"{k}={v!r}" for k, v in fields._data.items())
        return f"Namespace({inside})"


class AcquirerProxy(BaseProxy, name="AcquirerProxy"):
    """A managed `Lock`, `RLock`, `Semaphore` or `BoundedSemaphore`."""

    __slots__ = ()

    def __enter__(self) -> object:
        return self._call("acquire", (), {})

    def __exit__(self, kind: object, error: object, traceback: object) -> None:
        self._call("release", (), {})


class ConditionProxy(AcquirerProxy, name="ConditionProxy"):
    """A managed `Condition`; `wait_for` runs its block here, as Python's does."""

    __slots__ = ()

    def wait_for(self, predicate: object = MISSING, timeout: object = None) -> object:
        block = a_block(predicate, "wait_for", param="")
        seconds = a_timeout(timeout, "wait_for", None)
        result = block()
        if result:
            return result
        deadline = None if seconds is None else time.monotonic() + seconds
        while not result:
            left = None if deadline is None else deadline - time.monotonic()
            if left is not None and left <= 0:
                break
            wait = () if left is None else (_packed(_float(left), building=False),)
            self._call("wait", wait, {})
            result = block()
        return result


def _float(seconds: float) -> object:
    from poop.types.float import Float  # noqa: PLC0415 — circular

    return Float(seconds)


class EventProxy(BaseProxy, name="EventProxy"):
    """A managed `Event`."""

    __slots__ = ()


class BarrierProxy(BaseProxy, name="BarrierProxy"):
    """A managed `Barrier`."""

    __slots__ = ()


class AutoProxy(BaseProxy, name="AutoProxy"):
    """A managed `Queue` or `JoinableQueue`, as Python's `AutoProxy[Queue]`."""

    __slots__ = ()


def _proxies() -> dict[str, tuple[type[BaseProxy], type]]:
    from poop.types import queue_, threading_  # noqa: PLC0415 — circular
    from poop.types.array_ import Array  # noqa: PLC0415 — circular
    from poop.types.dict import Dict  # noqa: PLC0415 — circular
    from poop.types.list import List  # noqa: PLC0415 — circular
    from poop.types.set import Set  # noqa: PLC0415 — circular

    return {
        "list": (ListProxy, List),
        "dict": (DictProxy, Dict),
        "set": (SetProxy, Set),
        "Namespace": (NamespaceProxy, Dict),
        "Value": (ValueProxy, Cell),
        "Array": (ArrayProxy, Array),
        "Lock": (AcquirerProxy, threading_.Lock),
        "RLock": (AcquirerProxy, threading_.RLock),
        "Semaphore": (AcquirerProxy, threading_.Semaphore),
        "BoundedSemaphore": (AcquirerProxy, threading_.BoundedSemaphore),
        "Condition": (ConditionProxy, threading_.Condition),
        "Event": (EventProxy, threading_.Event),
        "Barrier": (BarrierProxy, threading_.Barrier),
        "Queue": (AutoProxy, queue_.Queue),
        "JoinableQueue": (AutoProxy, queue_.Queue),
    }


_REGISTERED = threading.Lock()

# `SyncManager` has a `dict` message, which its methods' annotations would read.
type _Named = dict[str, object]


class SyncManager(Object, name="SyncManager"):
    """Python's `SyncManager`: a forked server, and a message to build each value on it.

    `Multiprocessing.Manager()` answers one already started, as Python's
    does. The server is a fork, so it holds the program's own classes, and a
    value built on it can be any POOP value.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(self, *, ctx: object = None) -> None:
        from poop.types.multiprocessing_ import _context_of  # noqa: PLC0415 — circular

        with _REGISTERED:
            if "list" not in _Server._registry:  # ty: ignore[missing-attribute]
                _register()
        context = _context_of(ctx)
        if context.get_start_method() != "fork":
            raise PicklingError(
                f"a {context.get_start_method()!r} manager's server is sent what it "
                "holds pickled, and a program's values are built on it by blocks, "
                "which do not pickle — use the 'fork' context"
            )
        self._native = _Server(ctx=context)

    def start(self) -> NoneClass:
        from poop.types.multiprocessing_ import _answer  # noqa: PLC0415 — circular

        _answer(self._native.start)
        return none

    def shutdown(self) -> NoneClass:
        stop = getattr(self._native, "shutdown", None)
        if stop is not None:
            _across(stop)
        return none

    def join(self, timeout: object = None) -> NoneClass:
        seconds = a_timeout(timeout, "join", None)
        process = getattr(self._native, "_process", None)
        if process is not None:
            process.join(seconds)
        return none

    @property
    def address(self) -> object:
        from poop.types._bridge import to_poop  # noqa: PLC0415 — circular

        return to_poop(self._native.address)

    def _made(self, typeid: str, args: tuple[object, ...], kw: _Named) -> BaseProxy:
        if getattr(self._native, "_process", None) is None:
            raise mirrors.ValueError(
                f"the manager is not started, so it cannot build a {typeid}"
            )
        packed = tuple(_packed(a, building=True) for a in args)
        named = {k: _packed(v, building=True) for k, v in kw.items()}
        wire = _across(getattr(self._native, typeid))
        cls, kind = _proxies()[typeid]
        proxy = cls._of(wire, typeid, kind)
        proxy._call("__build__", packed, named)
        return proxy

    def list(self, *args: object) -> BaseProxy:
        return self._made("list", args, {})

    def dict(self, /, *args: object, **kw: object) -> BaseProxy:
        return self._made("dict", args, kw)

    def set(self, *args: object) -> BaseProxy:
        return self._made("set", args, {})

    def Namespace(self, /, **kw: object) -> BaseProxy:
        return self._made("Namespace", (), kw)

    def Value(self, typecode: object, value: object, lock: object = True) -> BaseProxy:
        return self._made("Value", (typecode, value, lock), {})

    def Array(
        self, typecode: object, sequence: object, lock: object = True
    ) -> BaseProxy:
        return self._made("Array", (typecode, sequence, lock), {})

    def Lock(self) -> BaseProxy:
        return self._made("Lock", (), {})

    def RLock(self) -> BaseProxy:
        return self._made("RLock", (), {})

    def Semaphore(self, value: object = MISSING) -> BaseProxy:
        return self._made("Semaphore", () if value is MISSING else (value,), {})

    def BoundedSemaphore(self, value: object = MISSING) -> BaseProxy:
        return self._made("BoundedSemaphore", () if value is MISSING else (value,), {})

    def Condition(self, lock: object = None) -> BaseProxy:
        return self._made("Condition", (lock,), {})

    def Event(self) -> BaseProxy:
        return self._made("Event", (), {})

    def Barrier(
        self, parties: object, action: object = None, timeout: object = None
    ) -> BaseProxy:
        return self._made("Barrier", (parties, action, timeout), {})

    def Queue(self, maxsize: object = MISSING) -> BaseProxy:
        return self._made("Queue", () if maxsize is MISSING else (maxsize,), {})

    def JoinableQueue(self, maxsize: object = MISSING) -> BaseProxy:
        return self._made("JoinableQueue", () if maxsize is MISSING else (maxsize,), {})

    def __enter__(self) -> Self:
        if getattr(self._native, "_process", None) is None:
            self.start()
        return self

    def __exit__(self, kind: object, error: object, traceback: object) -> None:
        self.shutdown()

    def __str__(self) -> str:
        state = "started" if getattr(self._native, "_process", None) else "initial"
        return f"<multiprocessing.managers.SyncManager state={state}>"


def manager(ctx: object = None) -> SyncManager:
    """`Multiprocessing.Manager()`: a `SyncManager`, started."""
    made = SyncManager(ctx=ctx)
    made.start()
    return made
