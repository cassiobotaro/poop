"""`Concurrent.futures`, the class that mirrors Python's `concurrent.futures` (ADR 257).

A `ThreadPoolExecutor` runs a program's blocks on Python's own pool of
threads, as `Threading` runs a block on a thread (ADR 227). A block cannot be
pickled, so a `ProcessPoolExecutor` runs each call in a process forked for
it, as `Multiprocessing.Pool` does (ADR 249): the child is a copy of the
program, the block included, and sends back the answer, or the error, that
POOP's pickle writes. At most `max_workers` children run at once.

A `Future` stands for Python's, so `wait` and `as_completed` are Python's own;
what they answer is the program's futures. A block that raises raises again
from `result`, as in Python.
"""

import logging
import multiprocessing
import os
import pickle
import threading
from concurrent import futures
from typing import TYPE_CHECKING, Any, Never, Self, cast, final

# `logging_` for its effect: `concurrent.futures` reports a callback that failed through
# `logging`, whose handler of last resort is POOP's once that module is loaded.
from poop.types import (
    logging_,  # noqa: F401
    mirrors,
)
from poop.types._argument import a_block, a_collection
from poop.types._conversion import seconds_of, whole_of
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._network import refuse_instances
from poop.types._raised import reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._unhandled import worded
from poop.types._unwrap import _is_absent, as_flag
from poop.types.boolean import to_boolean
from poop.types.error import Error
from poop.types.exceptions import module_mirror
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.set import Set
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from multiprocessing.connection import Connection
    from multiprocessing.process import BaseProcess

    from poop.types.none import NoneClass

# Where Python reports a callback, or an initializer, that failed.
logging.getLogger("concurrent.futures").addFilter(worded)

CancelledError = module_mirror(futures.CancelledError, "Exception")
InvalidStateError = module_mirror(futures.InvalidStateError, "Exception")
BrokenExecutor = module_mirror(futures.BrokenExecutor, "RuntimeError")
BrokenThreadPool = module_mirror(futures.thread.BrokenThreadPool, BrokenExecutor)
BrokenProcessPool = module_mirror(futures.process.BrokenProcessPool, BrokenExecutor)

_RAISED: dict[type[BaseException], Any] = {
    futures.CancelledError: CancelledError,
    futures.InvalidStateError: InvalidStateError,
    futures.thread.BrokenThreadPool: BrokenThreadPool,
    futures.process.BrokenProcessPool: BrokenProcessPool,
    futures.BrokenExecutor: BrokenExecutor,
    TimeoutError: mirrors.TimeoutError,
}


def _answer[R](fn: Callable[..., R], /, *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with an error of Python's `concurrent.futures` raised as its mirror."""
    try:
        return fn(*args, **kwargs)
    except tuple(_RAISED) as exc:
        reraise_programs_own(exc)
        mirror = next(m for native, m in _RAISED.items() if isinstance(exc, native))
        raise mirror(str(exc)) from None


def _seconds(value: object, selector: str) -> float | None:
    if _is_absent(value):
        return None
    raw = seconds_of(value)
    if raw is not MISSING:
        return float(raw)
    raise mirrors.TypeError(
        f"#{selector}'s timeout must be a number, got {article(type(value).__name__)}"
    )


def _workers(value: object, selector: str) -> int | None:
    if _is_absent(value):
        return None
    raw = whole_of(value)
    if raw is not MISSING:
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s max_workers must be an int, got {article(type(value).__name__)}"
    )


# --- futures -----------------------------------------------------------------


@final
class Future(Object, name="Future"):
    """Python's `concurrent.futures.Future`: a call's answer, once it has one."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: futures.Future[Any]

    def __init__(self) -> None:
        self._native = futures.Future()
        self._native._poop = self  # ty: ignore[missing-attribute]

    @classmethod
    def _of(cls, native: futures.Future[Any]) -> Self:
        held = getattr(native, "_poop", None)
        if isinstance(held, cls):
            return held
        made = object.__new__(cls)
        made._native = native
        native._poop = made  # ty: ignore[missing-attribute]
        return made

    def result(self, timeout: object = None) -> object:
        return _answer(self._native.result, _seconds(timeout, "result"))

    def exception(self, timeout: object = None) -> object:
        raised = _answer(self._native.exception, _seconds(timeout, "exception"))
        return none if raised is None else Error(raised)

    def done(self) -> Object:
        return to_boolean(self._native.done())

    def running(self) -> Object:
        return to_boolean(self._native.running())

    def cancelled(self) -> Object:
        return to_boolean(self._native.cancelled())

    def cancel(self) -> Object:
        return to_boolean(self._native.cancel())

    def add_done_callback(self, fn: object) -> NoneClass:
        block = a_block(fn, "add_done_callback", param="future")
        self._native.add_done_callback(lambda native: block(Future._of(native)))
        return none

    def set_running_or_notify_cancel(self) -> Object:
        return to_boolean(_answer(self._native.set_running_or_notify_cancel))

    def set_result(self, result: object) -> NoneClass:
        _answer(self._native.set_result, result)
        return none

    def set_exception(self, exception: object) -> NoneClass:
        if not isinstance(exception, BaseException):
            raise mirrors.TypeError(
                "#set_exception takes an exception, "
                f"got {article(type(exception).__name__)}"
            )
        _answer(self._native.set_exception, exception)
        return none

    def __str__(self) -> str:
        return repr(self._native)


def _natives(fs: object, selector: str) -> list[futures.Future[Any]]:
    found = []
    for item in a_collection(fs, selector):
        if not isinstance(item, Future):
            raise mirrors.TypeError(
                f"#{selector} waits on futures, got {article(type(item).__name__)}"
            )
        found.append(item._native)
    return found


@final
class DoneAndNotDoneFutures(Tuple, name="DoneAndNotDoneFutures"):
    """What `wait` answers: the `done` futures and the `not_done` ones."""

    __slots__ = ()

    @property
    def done(self) -> Object:
        return self.at(Int(0))

    @property
    def not_done(self) -> Object:
        return self.at(Int(1))

    def __str__(self) -> str:
        return f"{type(self).__name__}(done={self.done!r}, not_done={self.not_done!r})"

    def __repr__(self) -> str:
        return str(self)


@final
class AsCompleted(_IteratorBase[Future], name="as_completed"):
    """What `as_completed` answers: each future as it finishes."""

    __slots__ = ()

    @classmethod
    def _of(cls, natives: Iterator[futures.Future[Any]]) -> Self:
        made = object.__new__(cls)

        def each() -> Iterator[Future]:
            while True:
                try:
                    native = _answer(next, natives)
                except StopIteration:
                    return
                yield Future._of(native)

        _IteratorBase.__init__(made, each())
        return made


# --- executors ---------------------------------------------------------------


class Executor(Object, name="Executor"):
    """Python's `concurrent.futures.Executor`: `submit`, and `map` and `With` on it.

    A program's subclass answers `submit`; `map`, `shutdown` and `With` are
    written in terms of it, as Python's are.
    """

    __slots__ = ("__weakref__",)

    def submit(self, fn: object, /, *args: object, **kwargs: object) -> Future:  # noqa: ARG002 — the subclass answers it
        raise mirrors.NotImplementedError("Executor#submit is the subclass's to answer")

    def map(
        self,
        fn: object,
        *iterables: object,
        timeout: object = None,
        chunksize: object = 1,  # noqa: ARG002 — Python's processes take chunks; one fork per call here
        buffersize: object = None,  # noqa: ARG002 — every call is submitted at once, as Python's are without it
    ) -> Map:
        block = a_block(fn, "map", param="")
        seconds = _seconds(timeout, "map")
        columns = [list(a_collection(it, "map")) for it in iterables]
        submitted = [self.submit(block, *row) for row in zip(*columns, strict=False)]
        return Map._of(submitted, seconds)

    def shutdown(
        self,
        wait: object = True,  # noqa: ARG002 — nothing to wait for in the base
        *,
        cancel_futures: object = False,  # noqa: ARG002 — nothing to cancel in the base
    ) -> NoneClass:
        return none

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.shutdown(True)


@final
class Map(_IteratorBase[Object], name="map"):
    """What `Executor.map` answers: each call's answer, in order, as it is read."""

    __slots__ = ()

    @classmethod
    def _of(cls, submitted: list[Future], timeout: float | None) -> Self:
        made = object.__new__(cls)
        natives = [f._native for f in submitted]

        def each() -> Iterator[Object]:
            for native in natives:
                yield _answer(native.result, timeout)

        _IteratorBase.__init__(made, each())
        return made


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is None:
        raise mirrors.TypeError(
            f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
        )
    return flag


class _Pooled(Executor, name="PoolExecutor"):
    """An executor over one of Python's: `submit` and `shutdown` are the native's."""

    __slots__ = ("_native",)

    _native: futures.Executor

    def submit(self, fn: object, /, *args: object, **kwargs: object) -> Future:
        block = a_block(fn, "submit", param="")
        return Future._of(_answer(self._native.submit, block, *args, **kwargs))

    def shutdown(
        self, wait: object = True, *, cancel_futures: object = False
    ) -> NoneClass:
        self._native.shutdown(
            _flag(wait, "shutdown", "wait"),
            cancel_futures=_flag(cancel_futures, "shutdown", "cancel_futures"),
        )
        return none


@final
class ThreadPoolExecutor(_Pooled, name="ThreadPoolExecutor"):
    """Python's `ThreadPoolExecutor`: a program's blocks run on a pool of threads."""

    __slots__ = ()

    # In `__init__`, as Python's: what a subclass is built with reaches its own.
    def __init__(
        self,
        max_workers: object = None,
        thread_name_prefix: object = "",
        initializer: object = None,
        initargs: object = (),
    ) -> None:
        prefix = getattr(thread_name_prefix, "_value", thread_name_prefix)
        if not isinstance(prefix, str):
            raise mirrors.TypeError(
                "#ThreadPoolExecutor's thread_name_prefix must be a str, "
                f"got {article(type(thread_name_prefix).__name__)}"
            )
        start = (
            None
            if _is_absent(initializer)
            else a_block(initializer, "ThreadPoolExecutor", param="")
        )
        self._native = _answer(
            futures.ThreadPoolExecutor,
            _workers(max_workers, "ThreadPoolExecutor"),
            prefix,
            start,
            tuple(a_collection(initargs, "ThreadPoolExecutor")),
        )


def _broken() -> futures.process.BrokenProcessPool:
    return futures.process.BrokenProcessPool(
        "A process in the process pool was terminated abruptly while the "
        "future was running or pending."
    )


class _Children:
    """The processes an executor has running, which it may stop at once."""

    def __init__(
        self,
        initializer: Callable[..., object] | None,
        initargs: tuple[object, ...],
    ) -> None:
        self._initializer = initializer
        self._initargs = initargs
        self._lock = threading.Lock()
        self._running: set[BaseProcess] = set()
        self._stopped = False

    def prepare(self) -> None:
        """What each child does before its call."""
        if self._initializer is not None:
            self._initializer(*self._initargs)

    def start(
        self, child: Callable[[Connection, Connection], None]
    ) -> tuple[BaseProcess, Connection]:
        """`child` in a process of its own, and the end of the pipe it answers on.

        One at a time: a process forked beside this one would hold the pipe's
        other end open, and hide that this one died.
        """
        context = multiprocessing.get_context("fork")
        with self._lock:
            if self._stopped:
                raise _broken()
            reader, writer = context.Pipe(duplex=False)
            process = context.Process(target=child, args=(reader, writer), daemon=True)
            process.start()
            writer.close()
            self._running.add(process)
        return process, reader

    def ended(self, process: BaseProcess) -> None:
        with self._lock:
            self._running.discard(process)

    def stop(self, how: Callable[[BaseProcess], None]) -> None:
        with self._lock:
            self._stopped = True
            for process in self._running:
                how(process)


def _in_child(
    fn: Callable[..., object],
    args: tuple[object, ...],
    kwargs: dict[str, object],
    children: _Children,
) -> object:
    """`fn` called in a process forked for it; its answer or its error, back here."""
    from poop.types.multiprocessing_pool import _carried, _raised  # noqa: PLC0415 — circular
    from poop.types.pickle_ import dumped, loaded  # noqa: PLC0415 — circular

    def child(reader: Connection, writer: Connection) -> None:
        reader.close()
        try:
            children.prepare()
            sent = (True, dumped(fn(*args, **kwargs)))
        except BaseException as exc:  # noqa: BLE001 — carried to the parent, as Python's worker carries it
            sent = (False, _carried(exc))
        writer.send_bytes(pickle.dumps(sent))
        writer.close()

    process, reader = children.start(child)
    try:
        data = reader.recv_bytes()
    except EOFError as exc:
        reraise_programs_own(exc)
        raise _broken() from None
    finally:
        reader.close()
        process.join()
        children.ended(process)
    ok, payload = pickle.loads(data)  # noqa: S301 — written by this process's own fork
    if ok:
        return loaded(payload)
    raise _raised(payload)


class _ForkExecutor(futures.Executor):
    """Python's executor interface over forked children, `max_workers` at a time."""

    def __init__(
        self,
        max_workers: int | None,
        initializer: Callable[..., object] | None,
        initargs: tuple[object, ...],
    ) -> None:
        self._threads = futures.ThreadPoolExecutor(
            max_workers or os.process_cpu_count() or 1,
            thread_name_prefix="ForkProcessPoolWorker",
        )
        self._children = _Children(initializer, initargs)

    def submit(
        self, fn: Callable[..., object], /, *args: object, **kwargs: object
    ) -> futures.Future[object]:
        return self._threads.submit(_in_child, fn, args, kwargs, self._children)

    def shutdown(self, wait: bool = True, *, cancel_futures: bool = False) -> None:
        self._threads.shutdown(wait, cancel_futures=cancel_futures)

    def stop(self, how: Callable[[BaseProcess], None]) -> None:
        """Ends every child and takes no more, as Python's executor does."""
        self.shutdown(wait=False, cancel_futures=True)
        self._children.stop(how)


@final
class ProcessPoolExecutor(_Pooled, name="ProcessPoolExecutor"):
    """Python's `ProcessPoolExecutor`: each call runs in a child forked for it.

    A block cannot be pickled, so the child is forked with it, as
    `Multiprocessing.Pool`'s workers are; `mp_context` is 'fork' or none.
    """

    __slots__ = ()

    def __init__(
        self,
        max_workers: object = None,
        mp_context: object = None,
        initializer: object = None,
        initargs: object = (),
        *,
        max_tasks_per_child: object = None,  # noqa: ARG002 — every child runs one task
    ) -> None:
        if not _is_absent(mp_context):
            method = getattr(mp_context, "get_start_method", None)
            if method is None or str(method()) != "fork":
                raise mirrors.ValueError(
                    "a block does not pickle — a ProcessPoolExecutor runs its blocks "
                    "in forked children, from Multiprocessing.get_context('fork')"
                )
        count = _workers(max_workers, "ProcessPoolExecutor")
        if count is not None and count <= 0:
            raise mirrors.ValueError("max_workers must be greater than 0")
        start = (
            None
            if _is_absent(initializer)
            else a_block(initializer, "ProcessPoolExecutor", param="")
        )
        self._native = _ForkExecutor(
            count, start, tuple(a_collection(initargs, "ProcessPoolExecutor"))
        )

    def terminate_workers(self) -> NoneClass:
        """Stops the processes that are running, and takes no more calls."""
        cast("_ForkExecutor", self._native).stop(lambda child: child.terminate())
        return none

    def kill_workers(self) -> NoneClass:
        """`terminate_workers`, with a signal no process can catch."""
        cast("_ForkExecutor", self._native).stop(lambda child: child.kill())
        return none


# --- the module --------------------------------------------------------------


@final
class FuturesModule(Object, name="futures"):
    """Python's `concurrent.futures`, as a class: `Concurrent.futures.ThreadPoolExecutor()`.

    `tests/test_types/test_concurrent.py` holds the class to the names it mirrors.
    """

    __slots__ = ()

    Future = Future
    Executor = Executor
    ThreadPoolExecutor = ThreadPoolExecutor
    ProcessPoolExecutor = ProcessPoolExecutor
    CancelledError = CancelledError
    InvalidStateError = InvalidStateError
    BrokenExecutor = BrokenExecutor
    TimeoutError = mirrors.TimeoutError
    FIRST_COMPLETED = Str(futures.FIRST_COMPLETED)
    FIRST_EXCEPTION = Str(futures.FIRST_EXCEPTION)
    ALL_COMPLETED = Str(futures.ALL_COMPLETED)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        refuse_instances("Concurrent.futures", "Concurrent.futures.wait(fs)")

    @staticmethod
    def wait(
        fs: object, timeout: object = None, return_when: object = "ALL_COMPLETED"
    ) -> DoneAndNotDoneFutures:
        """The program's futures that are done, and the ones that are not."""
        natives = _natives(fs, "wait")
        when = getattr(return_when, "_value", return_when)
        if when not in {
            futures.FIRST_COMPLETED,
            futures.FIRST_EXCEPTION,
            futures.ALL_COMPLETED,
        }:
            raise mirrors.ValueError(
                "#wait's return_when must be FIRST_COMPLETED, FIRST_EXCEPTION or "
                f"ALL_COMPLETED, got {return_when}"
            )
        done, not_done = _answer(futures.wait, natives, _seconds(timeout, "wait"), when)
        return DoneAndNotDoneFutures(
            Set(*(Future._of(f) for f in done)), Set(*(Future._of(f) for f in not_done))
        )

    @staticmethod
    def as_completed(fs: object, timeout: object = None) -> AsCompleted:
        """Each of the program's futures as it finishes."""
        natives = _natives(fs, "as_completed")
        return AsCompleted._of(
            futures.as_completed(natives, _seconds(timeout, "as_completed"))
        )


@final
class Concurrent(Object, name="Concurrent"):
    """Python's `concurrent` package, as a class: `Concurrent.futures.ThreadPoolExecutor()`."""

    __slots__ = ()

    futures = FuturesModule

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Concurrent has no instances — send its module's classes messages, "
            "as in Concurrent.futures.ThreadPoolExecutor()"
        )
