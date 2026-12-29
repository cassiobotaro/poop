"""`asyncio`'s queues, reached as attributes of `Async`.

`Queue`, `LifoQueue` and `PriorityQueue` wrap CPython's and answer its
methods under its names
(`doc/adr/0128-async-exposes-tasks-primitives-and-queues.md`). `put`, `get`
and `join` answer a `Coroutine`; the rest answer at once. The items are POOP
values and pass through untouched. `maxsize` is a read-only attribute, as it
is a property in Python.
"""

import asyncio
from typing import TYPE_CHECKING

from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._hooked import begun, crossing, past
from poop.types._sentinel import MISSING
from poop.types.async_future import later
from poop.types.boolean import to_boolean
from poop.types.none import none
from poop.types.object import Object

if TYPE_CHECKING:
    from poop.types.boolean import Boolean
    from poop.types.coroutine import Coroutine
    from poop.types.int import Int
    from poop.types.none import NoneClass


def _as_it_is(item: object) -> object:
    return item


# `put` and `get` wait while the queue is full or empty and then send the ones
# that do not wait. An item crosses as the program's own.
_HOOKS = {
    name: crossing(name, sent=_as_it_is) for name in ("get_nowait", "put_nowait")
} | {name: crossing(name) for name in ("empty", "full", "qsize")}


class Queue(Object, name="Queue"):
    """`asyncio.Queue`: first in, first out."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _NATIVE: type[asyncio.Queue[object]] = asyncio.Queue
    _native: asyncio.Queue[object]

    def __init__(self, maxsize: object = MISSING) -> None:
        size = (
            0 if maxsize is MISSING else an_int(maxsize, type(self).__name__, "maxsize")
        )
        begun(self, self._NATIVE, _HOOKS)(size)

    def put(self, item: object) -> Coroutine:
        return later(lambda: past(self._native).put(item), f"{type(self).__name__}.put")

    def get(self) -> Coroutine:
        return later(past(self._native).get, f"{type(self).__name__}.get")

    def join(self) -> Coroutine:
        return later(self._native.join, f"{type(self).__name__}.join")

    def put_nowait(self, item: object) -> NoneClass:
        past(self._native).put_nowait(item)
        return none

    def get_nowait(self) -> object:
        return past(self._native).get_nowait()

    def task_done(self) -> NoneClass:
        self._native.task_done()
        return none

    def qsize(self) -> Int:
        return to_poop(past(self._native).qsize())

    def empty(self) -> Boolean:
        return to_boolean(past(self._native).empty())

    def full(self) -> Boolean:
        return to_boolean(past(self._native).full())

    def shutdown(self, immediate: object = MISSING) -> NoneClass:
        self._native.shutdown(
            False if immediate is MISSING else bool(to_python(immediate))
        )
        return none

    @property
    def maxsize(self) -> Int:
        return to_poop(self._native.maxsize)


class LifoQueue(Queue, name="LifoQueue"):
    """`asyncio.LifoQueue`: last in, first out."""

    __slots__ = ()

    _NATIVE = asyncio.LifoQueue


class PriorityQueue(Queue, name="PriorityQueue"):
    """`asyncio.PriorityQueue`: smallest first, as `Heapq` orders."""

    __slots__ = ()

    _NATIVE = asyncio.PriorityQueue
