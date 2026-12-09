"""`Queue`, the injected class that mirrors Python's `queue` module.

Built as `Cmd` is
(`doc/adr/0284-queue-is-an-injected-class-whose-queues-never-wait.md`): the
class holds `queue.__all__`, the four queues and the three exceptions, as
attributes. A queue wraps Python's own and holds POOP values untouched.

POOP has no threads, so no other code can put to a queue while a program
waits on it, nor take from one: a wait could only end with the answer it
would give at once. No message waits. `get` on an empty queue raises
`Queue.Empty` and `put` on a full one `Queue.Full` at once, whatever
`block` and `timeout` say, and `join` with a task left undone is refused
where Python's would wait forever.
"""

import queue
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import a_number, an_int
from poop.types._bridge import to_poop
from poop.types._message import article
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.boolean import Boolean, to_boolean
from poop.types.exceptions import module_mirror
from poop.types.none import none
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.int import Int
    from poop.types.none import NoneClass


Empty = module_mirror(queue.Empty, "Exception")
Full = module_mirror(queue.Full, "Exception")
ShutDown = module_mirror(queue.ShutDown, "Exception")


def _flag(value: object, selector: str, role: str, default: bool) -> bool:
    if _is_absent(value):
        return default
    if isinstance(value, (bool, Boolean)):
        return bool(value)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _no_wait(selector: str, block: object, timeout: object) -> None:
    """Guard `block` and `timeout`, which only say how long to wait.

    A queue never waits (the module docstring), so both are read only to
    refuse what Python refuses: a `timeout` that is not a number, or is
    negative.
    """
    _flag(block, selector, "block", True)
    if _is_absent(timeout):
        return
    seconds = a_number(timeout, selector, real=True)
    if seconds < 0:
        raise mirrors.ValueError(
            f"#{selector}'s timeout must be non-negative, got {seconds}"
        )


def _taken[R](fn: Callable[[], R]) -> R:
    """Python's answer to `fn`, with its native exceptions raised as mirrors."""
    try:
        return fn()
    except queue.Empty:
        raise Empty() from None
    except queue.Full:
        raise Full() from None
    except queue.ShutDown:
        raise ShutDown() from None


class Queue(Object, name="Queue"):
    """`queue.Queue`: first in, first out, bounded by `maxsize` when it is positive."""

    __slots__ = ("_raw",)

    _native: type[queue.Queue[object]] = queue.Queue

    def __init__(self, maxsize: object = MISSING) -> None:
        size = (
            0 if maxsize is MISSING else an_int(maxsize, type(self).__name__, "maxsize")
        )
        self._raw = self._native(size)

    def put(
        self, item: object, block: object = True, timeout: object = None
    ) -> NoneClass:
        _no_wait("put", block, timeout)
        _taken(lambda: self._raw.put(item, block=False))
        return none

    def put_nowait(self, item: object) -> NoneClass:
        _taken(lambda: self._raw.put_nowait(item))
        return none

    def get(self, block: object = True, timeout: object = None) -> object:
        _no_wait("get", block, timeout)
        return _taken(lambda: self._raw.get(block=False))

    def get_nowait(self) -> object:
        return _taken(self._raw.get_nowait)

    def task_done(self) -> NoneClass:
        try:
            self._raw.task_done()
        except ValueError:
            raise mirrors.ValueError(
                "#task_done was sent more times than items were put"
            ) from None
        return none

    def join(self) -> NoneClass:
        undone = self._raw.unfinished_tasks
        if undone:
            raise mirrors.RuntimeError(
                f"#join would wait forever: {undone} "
                f"{'item has' if undone == 1 else 'items have'} no task_done, "
                "and no other thread can send it"
            )
        return none

    def qsize(self) -> Int:
        return to_poop(self._raw.qsize())

    def empty(self) -> Boolean:
        return to_boolean(self._raw.empty())

    def full(self) -> Boolean:
        return to_boolean(self._raw.full())

    def shutdown(self, immediate: object = None) -> NoneClass:
        self._raw.shutdown(_flag(immediate, "shutdown", "immediate", False))
        return none

    @property
    def maxsize(self) -> Int:
        return to_poop(self._raw.maxsize)


class LifoQueue(Queue, name="LifoQueue"):
    """`queue.LifoQueue`: last in, first out."""

    __slots__ = ()

    _native = queue.LifoQueue


class PriorityQueue(Queue, name="PriorityQueue"):
    """`queue.PriorityQueue`: smallest first, as `Heapq` orders."""

    __slots__ = ()

    _native = queue.PriorityQueue


@final
class SimpleQueue(Object, name="SimpleQueue"):
    """`queue.SimpleQueue`: first in, first out, unbounded, with no task count."""

    __slots__ = ("_raw",)

    def __init__(self) -> None:
        self._raw: queue.SimpleQueue[object] = queue.SimpleQueue()

    def put(
        self, item: object, block: object = True, timeout: object = None
    ) -> NoneClass:
        _no_wait("put", block, timeout)
        self._raw.put(item)
        return none

    def put_nowait(self, item: object) -> NoneClass:
        self._raw.put_nowait(item)
        return none

    def get(self, block: object = True, timeout: object = None) -> object:
        _no_wait("get", block, timeout)
        return _taken(lambda: self._raw.get(block=False))

    def get_nowait(self) -> object:
        return _taken(self._raw.get_nowait)

    def qsize(self) -> Int:
        return to_poop(self._raw.qsize())

    def empty(self) -> Boolean:
        return to_boolean(self._raw.empty())


@final
class QueueModule(Object, name="Queue"):
    """Python's `queue`, as a class: `Queue.Queue()`.

    Every name in Python 3.15's `queue.__all__`.
    `tests/test_types/test_queue.py` holds the class to it.
    """

    __slots__ = ()

    Queue = Queue
    LifoQueue = LifoQueue
    PriorityQueue = PriorityQueue
    SimpleQueue = SimpleQueue
    Empty = Empty
    Full = Full
    ShutDown = ShutDown

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Queue has no instances — build one of its queues, as in Queue.Queue()"
        )
