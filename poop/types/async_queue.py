"""`asyncio`'s queues, reached as attributes of `Async`.

`Queue`, `LifoQueue` and `PriorityQueue` wrap CPython's and answer its
methods under its names
(`doc/adr/0140-async-exposes-tasks-primitives-and-queues.md`). `put`, `get`
and `join` answer a `Coroutine`; the rest answer at once. The items are POOP
values and pass through untouched. `maxsize` is a read-only attribute, as it
is a property in Python.
"""

import asyncio
from typing import TYPE_CHECKING

from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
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


class Queue(Object, name="Queue"):
    """`asyncio.Queue`: first in, first out."""

    __slots__ = ("_raw",)

    _native: type[asyncio.Queue[object]] = asyncio.Queue

    def __init__(self, maxsize: object = MISSING) -> None:
        size = (
            0 if maxsize is MISSING else an_int(maxsize, type(self).__name__, "maxsize")
        )
        self._raw = self._native(size)

    def put(self, item: object) -> Coroutine:
        return later(lambda: self._raw.put(item), f"{type(self).__name__}.put")

    def get(self) -> Coroutine:
        return later(self._raw.get, f"{type(self).__name__}.get")

    def join(self) -> Coroutine:
        return later(self._raw.join, f"{type(self).__name__}.join")

    def put_nowait(self, item: object) -> NoneClass:
        self._raw.put_nowait(item)
        return none

    def get_nowait(self) -> object:
        return self._raw.get_nowait()

    def task_done(self) -> NoneClass:
        self._raw.task_done()
        return none

    def qsize(self) -> Int:
        return to_poop(self._raw.qsize())

    def empty(self) -> Boolean:
        return to_boolean(self._raw.empty())

    def full(self) -> Boolean:
        return to_boolean(self._raw.full())

    def shutdown(self, immediate: object = MISSING) -> NoneClass:
        self._raw.shutdown(
            False if immediate is MISSING else bool(to_python(immediate))
        )
        return none

    @property
    def maxsize(self) -> Int:
        return to_poop(self._raw.maxsize)


class LifoQueue(Queue, name="LifoQueue"):
    """`asyncio.LifoQueue`: last in, first out."""

    __slots__ = ()

    _native = asyncio.LifoQueue


class PriorityQueue(Queue, name="PriorityQueue"):
    """`asyncio.PriorityQueue`: smallest first, as `Heapq` orders."""

    __slots__ = ()

    _native = asyncio.PriorityQueue
