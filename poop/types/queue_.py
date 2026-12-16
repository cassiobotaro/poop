"""`Queue`, the injected class that mirrors Python's `queue` module.

Built as `Cmd` is
(`doc/adr/0201-queue-is-an-injected-class-whose-queues-never-wait.md`): the
class holds `queue.__all__`, the four queues and the three exceptions, as
attributes. A queue wraps Python's own and holds POOP values untouched.

A queue waits as Python's does
(`doc/adr/0230-a-queue-waits-as-python-s-does.md`): another thread
(`Threading`) puts to it or takes from it while a program waits, so `get`
on an empty queue and `put` on a full one wait for `timeout` seconds, or
until another thread acts when `block` is true and `timeout` none, and
`join` waits until every item put has had its `task_done`.
"""

import queue
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import a_number, an_int
from poop.types._bridge import to_poop
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent, as_flag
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
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _wait(selector: str, block: object, timeout: object) -> tuple[bool, float | None]:
    """`block` and `timeout` as Python's queue reads them, or POOP's refusal.

    Python refuses a `timeout` that is not a number, or is negative, only
    when `block` is true; POOP refuses it either way, as ADR 201 did.
    """
    flag = _flag(block, selector, "block", True)
    if _is_absent(timeout):
        return flag, None
    seconds = a_number(timeout, selector, real=True)
    if seconds < 0:
        raise mirrors.ValueError(
            f"#{selector}'s timeout must be non-negative, got {seconds}"
        )
    return flag, seconds


def _taken[R](fn: Callable[[], R]) -> R:
    """Python's answer to `fn`, with its native exceptions raised as mirrors."""
    try:
        return fn()
    except queue.Empty as exc:
        reraise_programs_own(exc)
        raise Empty() from None
    except queue.Full as exc:
        reraise_programs_own(exc)
        raise Full() from None
    except queue.ShutDown as exc:
        reraise_programs_own(exc)
        raise ShutDown() from None
    except OverflowError as exc:
        # Only a timeout overflows, and CPython names its C clock type.
        reraise_programs_own(exc)
        raise mirrors.OverflowError(
            "timeout is longer than Threading.TIMEOUT_MAX seconds"
        ) from None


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
        flag, seconds = _wait("put", block, timeout)
        _taken(lambda: self._raw.put(item, flag, seconds))
        return none

    def put_nowait(self, item: object) -> NoneClass:
        _taken(lambda: self._raw.put_nowait(item))
        return none

    def get(self, block: object = True, timeout: object = None) -> object:
        flag, seconds = _wait("get", block, timeout)
        return _taken(lambda: self._raw.get(flag, seconds))

    def get_nowait(self) -> object:
        return _taken(self._raw.get_nowait)

    def task_done(self) -> NoneClass:
        try:
            self._raw.task_done()
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrors.ValueError(
                "#task_done was sent more times than items were put"
            ) from None
        return none

    def join(self) -> NoneClass:
        self._raw.join()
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
        # Python's never waits: an unbounded queue is never full.
        _wait("put", block, timeout)
        self._raw.put(item)
        return none

    def put_nowait(self, item: object) -> NoneClass:
        self._raw.put_nowait(item)
        return none

    def get(self, block: object = True, timeout: object = None) -> object:
        flag, seconds = _wait("get", block, timeout)
        return _taken(lambda: self._raw.get(flag, seconds))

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
