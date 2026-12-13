"""`Future` and `Task`, the values `Async` answers for work left running.

Each wraps CPython's `asyncio.Future` or `asyncio.Task` and answers the
methods a program acts on, under Python's names
(`doc/adr/0140-async-exposes-tasks-primitives-and-queues.md`). The methods
that hand out the event loop, the coroutine's frame or a context
(`get_loop`, `get_coro`, `get_stack`, `print_stack`, `get_context`) are left
out, as `Coroutine` leaves out `cr_frame`.

A native future is wrapped once for as long as the program holds the wrapper:
`Async.current_task()` sent twice answers the same `Task`, so `==` and a
`set` of tasks behave as they do in Python.
"""

import asyncio
import weakref
from typing import TYPE_CHECKING, Never, Self, cast

from poop.types import mirrors
from poop.types._argument import a_block
from poop.types._bridge import to_poop, to_python
from poop.types._message import describe_operand
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.coroutine import Coroutine, discard
from poop.types.error import Error
from poop.types.exceptions import PoopExcMeta
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Generator
    from collections.abc import Coroutine as _Raw

    from poop.types.boolean import Boolean
    from poop.types.int import Int
    from poop.types.none import NoneClass


def loop_is_running() -> bool:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True


def require_loop(selector: str, handed: tuple[object, ...] = ()) -> None:
    """Refuse `selector` outside a running coroutine, closing what it was handed.

    CPython's `create_task` and `shield` refuse in the same words, but leave a
    coroutine they were handed unawaited, and the refusal would be followed by
    a warning about a coroutine the program never meant to drop.
    """
    if loop_is_running():
        return
    for value in handed:
        discard(value)
    raise mirrors.RuntimeError(
        f"no running event loop — send #{selector} inside an async method"
    )


async def _awaited(awaitable: Awaitable[object]) -> object:
    return await awaitable


async def answered(awaitable: Awaitable[object]) -> object:
    """What `awaitable` answers, as a POOP value: `asyncio` answers `True`,
    `None` and counts where a program expects `Boolean`, `none` and `Int`."""
    return to_poop(await awaitable)


async def _later(make: Callable[[], Awaitable[object]]) -> object:
    return to_poop(await make())


def later(make: Callable[[], Awaitable[object]], name: str) -> Coroutine:
    """A `Coroutine` that, awaited, awaits what `make` answers, as a POOP value.

    `make` runs at the await, not now: a native coroutine made at the send
    and dropped with its `Coroutine` would warn that it was never awaited
    even after the `Coroutine` was closed. Named after Python's method, as
    CPython's warning for a dropped `lock.acquire()` names `Lock.acquire`.
    """
    raw = _later(make)
    raw.__name__ = name.rpartition(".")[2]
    raw.__qualname__ = name
    return Coroutine._of(raw)


def coroutine_of(value: object) -> _Raw[object, object, object]:
    """The native coroutine a task runs for `value`, an awaitable.

    `asyncio` schedules only a real coroutine. A `Coroutine` holds one; any
    other awaitable a program holds (a `Try`, a `Future`) is awaited by one.
    """
    if isinstance(value, Coroutine):
        return value._raw
    return _awaited(cast("Awaitable[object]", value))


def awaitable_of(value: object) -> Awaitable[object]:
    """What `asyncio` awaits for `value`: the native future behind a `Future`,
    or the value itself."""
    if isinstance(value, Future):
        return value._raw
    return cast("Awaitable[object]", value)


def a_future(value: object, selector: str) -> asyncio.Future[object]:
    """The native future behind a `Future` or `Task`, or POOP's refusal."""
    if isinstance(value, Future):
        return value._raw
    hint = " — wrap it with Async.create_task" if isinstance(value, Coroutine) else ""
    raise mirrors.TypeError(
        f"#{selector} expects tasks or futures, got {describe_operand(value)}{hint}"
    )


_WRAPPERS: weakref.WeakValueDictionary[int, Future] = weakref.WeakValueDictionary()


def wrap(native: asyncio.Future[object]) -> Future:
    """The `Future` or `Task` standing for `native`, the same one while held.

    Keyed by identity: the wrapper holds `native`, so the id is not reused
    while the entry lives.
    """
    wrapper = _WRAPPERS.get(id(native))
    if wrapper is None:
        kind = Task if isinstance(native, asyncio.Task) else Future
        wrapper = kind._of(native)
        _WRAPPERS[id(native)] = wrapper
    return wrapper


def an_exception(value: object, selector: str) -> BaseException | type[BaseException]:
    """An exception a program can hand `set_exception`: a caught one, a
    mirror class, or an instance of one."""
    if isinstance(value, Error):
        return value._exception
    if isinstance(value, (PoopExcMeta, BaseException)):
        return cast("BaseException | type[BaseException]", value)
    raise mirrors.TypeError(
        f"#{selector} expects an exception, got {describe_operand(value)}"
    )


def a_message(value: object, selector: str) -> str | None:
    if _is_absent(value):
        return None
    if isinstance(value, Str):
        return str(value)
    raise mirrors.TypeError(
        f"#{selector}'s msg must be a str or none, got {describe_operand(value)}"
    )


class _Callback:
    """A block as `add_done_callback` calls it: with the `Future`, not the
    native one. Equal to another for the same block, which is how
    `remove_done_callback` finds it."""

    __slots__ = ("_block",)

    def __init__(self, block: Callable[[Future], object]) -> None:
        self._block = block

    def __call__(self, native: asyncio.Future[object]) -> None:
        self._block(wrap(native))

    def __eq__(self, other: object) -> bool:
        return isinstance(other, _Callback) and other._block is self._block

    def __hash__(self) -> int:
        return id(self._block)


class Future(Object, name="Future"):
    """`asyncio.Future`: a value that will be set, awaited with `.await_()`."""

    __slots__ = ("__weakref__", "_raw")

    def __init__(self) -> None:
        require_loop("Future")
        self._raw = asyncio.Future()
        _WRAPPERS[id(self._raw)] = self

    @classmethod
    def _of(cls, native: asyncio.Future[object]) -> Self:
        wrapper = object.__new__(cls)
        wrapper._raw = native
        return wrapper

    def __await__(self) -> Generator[object, None, object]:
        return self._raw.__await__()

    def result(self) -> object:
        return to_poop(self._raw.result())

    def exception(self) -> Error | NoneClass:
        failure = self._raw.exception()
        return none if failure is None else Error(failure)

    def done(self) -> Boolean:
        return to_boolean(self._raw.done())

    def cancelled(self) -> Boolean:
        return to_boolean(self._raw.cancelled())

    def cancel(self, msg: object = none) -> Boolean:
        return to_boolean(self._raw.cancel(a_message(msg, "cancel")))

    def set_result(self, result: object) -> NoneClass:
        self._raw.set_result(result)
        return none

    def set_exception(self, exception: object) -> NoneClass:
        self._raw.set_exception(an_exception(exception, "set_exception"))
        return none

    def add_done_callback(self, fn: object = MISSING) -> NoneClass:
        block = a_block(fn, "add_done_callback", param="future")
        self._raw.add_done_callback(_Callback(block))
        return none

    def remove_done_callback(self, fn: object = MISSING) -> Int:
        block = a_block(fn, "remove_done_callback", param="future")
        return to_poop(self._raw.remove_done_callback(_Callback(block)))


class Task(Future, name="Task"):
    """`asyncio.Task`: a coroutine left running on the event loop.

    `Async.Task(coroutine)` builds one, as `Async.create_task` does.
    """

    __slots__ = ()

    def __init__(
        self,
        coro: object = MISSING,
        *,
        name: object = none,
        eager_start: object = none,
    ) -> None:
        native = new_task(coro, "Task", name, eager_start)
        self._raw = native
        _WRAPPERS[id(native)] = self

    def get_name(self) -> Str:
        return Str(cast("asyncio.Task[object]", self._raw).get_name())

    def set_name(self, value: object) -> NoneClass:
        cast("asyncio.Task[object]", self._raw).set_name(str(value))
        return none

    def cancelling(self) -> Int:
        return to_poop(cast("asyncio.Task[object]", self._raw).cancelling())

    def uncancel(self) -> Int:
        return to_poop(cast("asyncio.Task[object]", self._raw).uncancel())


def new_task(
    coro: object,
    selector: str,
    name: object,
    eager_start: object,
    spawn: Callable[..., asyncio.Task[object]] | None = None,
) -> asyncio.Task[object]:
    """A native task running `coro`, after POOP's checks on what it was handed.

    `spawn` builds it, the running loop's `create_task` unless a `TaskGroup`
    hands its own (ADR 353).
    """
    if coro is MISSING:
        raise mirrors.TypeError(f"#{selector} expects a coroutine, got nothing")
    if not _is_awaitable(coro):
        raise mirrors.TypeError(
            f"#{selector} expects a coroutine, got {describe_operand(coro)}"
        )
    if not _is_absent(name) and not isinstance(name, Str):
        discard(coro)
        raise mirrors.TypeError(
            f"#{selector}'s name must be a str or none, got {describe_operand(name)}"
        )
    require_loop(selector, (coro,))
    eager = False if _is_absent(eager_start) else bool(to_python(eager_start))
    return (spawn or asyncio.get_running_loop().create_task)(
        coroutine_of(coro),
        name=None if _is_absent(name) else str(name),
        eager_start=eager,
    )


def _is_awaitable(value: object) -> bool:
    return hasattr(type(value), "__await__")


def no_instances(name: str) -> Never:
    raise mirrors.TypeError(f"cannot create '{name}' instances")
