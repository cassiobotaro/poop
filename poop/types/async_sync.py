"""`asyncio`'s synchronization primitives, reached as attributes of `Async`.

`Lock`, `Event`, `Condition`, `Semaphore`, `BoundedSemaphore` and `Barrier`
each wrap CPython's class and answer its methods under its names
(`doc/adr/0128-async-exposes-tasks-primitives-and-queues.md`). A method that
is a coroutine in Python answers a `Coroutine`, awaited with `.await_()`; one
that is not answers at once. Python's properties are read-only attributes.

The ones Python enters with `async with` are entered with `AsyncWith`:
`AsyncWith(lambda: lock).do(lambda _: self.critical())`. Entering acquires
and answers `none`, as Python's `async with lock` binds `None`.
"""

import asyncio
from typing import TYPE_CHECKING, Any

from poop.types import mirrors
from poop.types._argument import a_block, an_int
from poop.types._bridge import to_poop
from poop.types._hooked import awaiting, begun, crossing, past
from poop.types._message import describe_operand
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.async_future import later
from poop.types.boolean import to_boolean
from poop.types.none import none
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from poop.types.boolean import Boolean
    from poop.types.coroutine import Coroutine
    from poop.types.int import Int
    from poop.types.none import NoneClass


def _coroutine(
    owner: object, make: Callable[[], Awaitable[object]], name: str
) -> Coroutine:
    return later(make, f"{type(owner).__name__}.{name}")


def _value_error(exc: ValueError) -> Exception:
    """`asyncio`'s value refusal as its mirror, with its own sentence: those
    reached here name no call and no operator (`Semaphore released too many
    times`, `parties must be >= 1`)."""
    return mirrored_value_error(exc)


# What a lock and a semaphore ask themselves for, entering and leaving a block,
# and what a condition and a barrier do: `wait_for` waits again and again, and
# `notify_all` notifies as many as there are.
_HOOKS = {
    "acquire": awaiting("acquire"),
    "locked": crossing("locked"),
    "release": crossing("release"),
}
_WAITING = {"notify": crossing("notify"), "wait": awaiting("wait")}


class _Acquirable(Object, name="object"):
    """What `Lock`, `Condition` and the semaphores share: `acquire`, `release`,
    `locked`, and the asynchronous context manager protocol."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any

    @property
    def _own(self) -> Any:  # noqa: ANN401 — the native object, as `super()` sees it
        return past(self._native)

    def acquire(self) -> Coroutine:
        return _coroutine(self, self._own.acquire, "acquire")

    def release(self) -> NoneClass:
        try:
            self._own.release()
        except ValueError as exc:
            reraise_programs_own(exc)
            raise _value_error(exc) from None
        return none

    def locked(self) -> Boolean:
        return to_boolean(self._own.locked())

    async def __aenter__(self) -> NoneClass:
        await self._native.acquire()
        return none

    async def __aexit__(self, kind: object, error: object, traceback: object) -> None:
        self.release()


class Lock(_Acquirable, name="Lock"):
    """`asyncio.Lock`: one holder at a time."""

    __slots__ = ()

    def __init__(self) -> None:
        begun(self, asyncio.Lock, _HOOKS)()


class Semaphore(_Acquirable, name="Semaphore"):
    """`asyncio.Semaphore`: at most `value` holders at a time."""

    __slots__ = ()

    _NATIVE: type[asyncio.Semaphore] = asyncio.Semaphore

    def __init__(self, value: object = MISSING) -> None:
        count = 1 if value is MISSING else an_int(value, type(self).__name__, "value")
        try:
            begun(self, self._NATIVE, _HOOKS)(count)
        except ValueError as exc:
            reraise_programs_own(exc)
            raise _value_error(exc) from None


class BoundedSemaphore(Semaphore, name="BoundedSemaphore"):
    """`asyncio.BoundedSemaphore`: a `Semaphore` that refuses a release past
    its initial value."""

    __slots__ = ()

    _NATIVE = asyncio.BoundedSemaphore


class Condition(_Acquirable, name="Condition"):
    """`asyncio.Condition`: a lock that tasks wait on until notified."""

    __slots__ = ()

    def __init__(self, lock: object = none) -> None:
        if _is_absent(lock):
            begun(self, asyncio.Condition, _WAITING)()
        elif isinstance(lock, Lock):
            begun(self, asyncio.Condition, _WAITING)(lock._native)
        else:
            raise mirrors.TypeError(
                f"#Condition's lock must be a Lock or none, got {describe_operand(lock)}"
            )

    @property
    def _own(self) -> Any:  # noqa: ANN401 — the native object
        # Python's holds the lock's own `acquire`, `release` and `locked`.
        return self._native

    def wait(self) -> Coroutine:
        return _coroutine(self, past(self._native).wait, "wait")

    def wait_for(self, predicate: object = MISSING) -> Coroutine:
        block = a_block(predicate, "wait_for", param="")
        return _coroutine(self, lambda: past(self._native).wait_for(block), "wait_for")

    def notify(self, n: object = MISSING) -> NoneClass:
        past(self._native).notify(1 if n is MISSING else an_int(n, "notify", "n"))
        return none

    def notify_all(self) -> NoneClass:
        past(self._native).notify_all()
        return none


class Event(Object, name="Event"):
    """`asyncio.Event`: a flag that tasks wait on until it is set."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(self) -> None:
        self._native = asyncio.Event()

    def wait(self) -> Coroutine:
        return _coroutine(self, self._native.wait, "wait")

    def set(self) -> NoneClass:
        self._native.set()
        return none

    def clear(self) -> NoneClass:
        self._native.clear()
        return none

    def is_set(self) -> Boolean:
        return to_boolean(self._native.is_set())


class Barrier(Object, name="Barrier"):
    """`asyncio.Barrier`: tasks wait until `parties` of them have arrived."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(self, parties: object = MISSING) -> None:
        if parties is MISSING:
            raise mirrors.TypeError("#Barrier expects parties, got nothing")
        try:
            begun(self, asyncio.Barrier, _WAITING)(
                an_int(parties, "Barrier", "parties")
            )
        except ValueError as exc:
            reraise_programs_own(exc)
            raise _value_error(exc) from None

    def wait(self) -> Coroutine:
        return _coroutine(self, past(self._native).wait, "wait")

    def reset(self) -> Coroutine:
        return _coroutine(self, past(self._native).reset, "reset")

    def abort(self) -> Coroutine:
        return _coroutine(self, past(self._native).abort, "abort")

    async def __aenter__(self) -> Int:
        return to_poop(await self._native.wait())

    async def __aexit__(self, kind: object, error: object, traceback: object) -> None:
        return None

    # --- Python's properties, as read-only attributes ---

    @property
    def parties(self) -> Int:
        return to_poop(self._native.parties)

    @property
    def n_waiting(self) -> Int:
        return to_poop(self._native.n_waiting)

    @property
    def broken(self) -> Boolean:
        return to_boolean(self._native.broken)
