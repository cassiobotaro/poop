"""`Multiprocessing.Pool`: worker processes that run a block over many arguments (ADR 249).

Python's `Pool` starts its workers once and sends each task's function to
them pickled. A block is a function of the running program and does not
pickle (ADR 229), so POOP's `Pool` forks its workers for each call instead:
a forked worker is a copy of the program, the block included. A call's
arguments are dealt out in chunks, as Python's are, and each answer comes
back written as `Pickle.dumps` writes it. What a program sees is Python's
`Pool`: `map`, `starmap`, `apply`, `imap`, `imap_unordered`, their `_async`
forms with their `AsyncResult`, `close`, `terminate`, `join` and `With`.

The one difference a program can observe: a worker's own state does not
last from one call to the next, since each call's workers are new. The
`initializer` runs in each of them before its first task.
"""

import multiprocessing
import multiprocessing.connection
import os
import pickle
import threading
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_block, a_collection, an_int
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._unwrap import _is_absent
from poop.types.boolean import Boolean, to_boolean
from poop.types.error import Error
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.pickle_ import PicklingError, dumped, loaded
from poop.types.threading_ import (
    _invoke_excepthook,
    _thread_of,
    a_timeout,
    call_arguments,
)

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from poop.types.none import NoneClass

type Call = tuple[tuple[object, ...], dict[str, object]]

_RUN, _CLOSE, _TERMINATE = "RUN", "CLOSE", "TERMINATE"


# --- an error, carried from a worker -----------------------------------------


def _carried(exc: BaseException) -> bytes:
    """`exc`, written so the parent can raise it again.

    A raised error does not pickle (only POOP's values and a program's own
    objects do), so its class travels as its identity, the same in the parent
    a fork copied, and its arguments as POOP's pickle writes them.
    """
    cls = type(exc)
    try:
        args: bytes | None = dumped(List(*(_poop(a) for a in exc.args)))
    except Exception:  # noqa: BLE001 — an argument that does not pickle is sent as the message
        args = None
    return pickle.dumps((id(cls), cls.__qualname__, args, str(exc)))


def _poop(value: object) -> Any:  # noqa: ANN401 — a POOP value of any class
    from poop.types._bridge import to_poop  # noqa: PLC0415 — circular

    return to_poop(value)


def _exception_classes() -> Iterator[type[BaseException]]:
    seen: set[int] = set()
    stack: list[type[BaseException]] = [BaseException]
    while stack:
        cls = stack.pop()
        if id(cls) in seen:
            continue
        seen.add(id(cls))
        yield cls
        stack.extend(cls.__subclasses__())


def _raised(data: bytes) -> BaseException:
    """The error a worker carried, built again in this process."""
    identity, qualname, args, message = pickle.loads(data)  # noqa: S301 — written by this process's own fork
    cls = next(
        (
            c
            for c in _exception_classes()
            if id(c) == identity and c.__qualname__ == qualname
        ),
        None,
    )
    if cls is None:
        return mirrors.RuntimeError(f"{qualname}: {message}")
    attempts = [] if args is None else [lambda: cls(*loaded(args))]  # ty: ignore[not-iterable]
    attempts.append(lambda: cls(message))
    for attempt in attempts:
        try:
            return attempt()
        except Exception:  # noqa: BLE001, S112 — a class its arguments do not rebuild is tried with its message
            continue
    return mirrors.RuntimeError(f"{qualname}: {message}")


# --- one call's workers ------------------------------------------------------


class _Batch:
    """The workers forked for one call, and the answers they send back."""

    __slots__ = ("_finished", "_left", "_results", "_workers", "count")

    def __init__(
        self, pool: Pool, fn: Callable[..., object], calls: list[Call], chunksize: int
    ) -> None:
        context = multiprocessing.get_context("fork")
        chunks = [
            list(range(start, min(start + chunksize, len(calls))))
            for start in range(0, len(calls), chunksize)
        ]
        size = max(1, min(pool._size, len(chunks)))
        tasks = context.SimpleQueue()
        for chunk in chunks:
            tasks.put(chunk)
        for _ in range(size):
            tasks.put(None)
        self._results = context.SimpleQueue()
        results = self._results
        initializer, initargs = pool._initializer, pool._initargs

        def work() -> None:
            if initializer is not None:
                initializer(*initargs)
            while (chunk := tasks.get()) is not None:
                for index in chunk:
                    args, kwargs = calls[index]
                    try:
                        answer = (index, True, dumped(fn(*args, **kwargs)))
                    except BaseException as exc:  # noqa: BLE001 — carried to the parent, as Python's worker carries it
                        answer = (index, False, _carried(exc))
                    results.put(answer)

        self.count = len(calls)
        self._left = len(calls)
        self._finished = False
        # Named as Python's workers are, `ForkPoolWorker-1` and so on.
        self._workers = [
            context.Process(target=work, name=f"ForkPoolWorker-{n}", daemon=True)
            for n in range(1, size + 1)
        ]
        for worker in self._workers:
            worker.start()
        tasks.close()

    def answers(self) -> Iterator[tuple[int, bool, Any]]:
        """Each answer as it arrives: its index, whether it succeeded, and it."""
        if self._finished and self._left:
            raise _process_error()("the pool was terminated before it answered")
        reader = self._results._reader  # ty: ignore[missing-attribute]
        while self._left:
            ready = multiprocessing.connection.wait(
                [reader, *(w.sentinel for w in self._workers)]
            )
            if reader in ready:
                index, ok, data = self._results.get()
                self._left -= 1
                yield index, ok, loaded(data) if ok else _raised(data)
                continue
            failed = [w.exitcode for w in self._workers if w.exitcode not in {None, 0}]
            if failed and not self._results._reader.poll():  # ty: ignore[missing-attribute]
                self.terminate()
                self.finish()
                raise _process_error()(
                    f"a worker of the pool ended with exit code {failed[0]} "
                    "before it answered"
                )
        self.finish()

    def finish(self) -> None:
        if self._finished:
            return
        for worker in self._workers:
            worker.join()
        self._results.close()
        self._finished = True

    def terminate(self) -> None:
        """The workers stopped; whoever reads the answers finds them ended."""
        for worker in self._workers:
            if worker.is_alive():
                worker.terminate()


def _process_error() -> Any:  # noqa: ANN401 — the mirror class
    from poop.types.multiprocessing_ import ProcessError  # noqa: PLC0415 — circular

    return ProcessError


# --- results -----------------------------------------------------------------


class AsyncResult(Object, name="AsyncResult"):
    """What an `_async` call answers: `get` waits for the answer and answers it."""

    __slots__ = ("__weakref__", "_answer", "_done", "_error", "_thread")

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            f"{cls.__name__} has no constructor — a pool's _async messages answer one"
        )

    @classmethod
    def _collecting(
        cls,
        batch: _Batch,
        shape: Callable[[list[Any]], object],
        callback: Callable[[object], object] | None,
        error_callback: Callable[[object], object] | None,
        pool: Pool,
    ) -> AsyncResult:
        made = object.__new__(cls)
        made._answer = none
        made._error = None
        made._done = threading.Event()

        def collect() -> None:
            try:
                made._answer = shape(_ordered(batch))
            except BaseException as exc:  # noqa: BLE001 — answered by get, as Python's result answers it
                made._error = exc
            # As Python's result does: the callback runs before `get` answers,
            # and one that fails leaves `get` with no answer.
            try:
                if made._error is None and callback is not None:
                    callback(made._answer)
                if made._error is not None and error_callback is not None:
                    error_callback(Error(made._error))
            except BaseException as exc:  # noqa: BLE001 — reported, as a thread's is
                _invoke_excepthook(exc, _thread_of(threading.current_thread()))
                return
            made._done.set()

        made._thread = threading.Thread(target=collect, daemon=True)
        made._thread.start()
        pool._pending.append((batch, made))
        return made

    def get(self, timeout: object = None) -> object:
        seconds = a_timeout(timeout, "get", None)
        if not self._done.wait(seconds):
            raise _timeout_error()()
        if self._error is not None:
            raise self._error
        return self._answer

    def wait(self, timeout: object = None) -> NoneClass:
        self._done.wait(a_timeout(timeout, "wait", None))
        return none

    def ready(self) -> Boolean:
        return to_boolean(self._done.is_set())

    def successful(self) -> Boolean:
        if not self._done.is_set():
            raise mirrors.ValueError(f"{self!s} not ready")
        return to_boolean(self._error is None)

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class ApplyResult(AsyncResult, name="ApplyResult"):
    """What `apply_async` answers."""

    __slots__ = ()


@final
class MapResult(AsyncResult, name="MapResult"):
    """What `map_async` and `starmap_async` answer."""

    __slots__ = ()


def _timeout_error() -> Any:  # noqa: ANN401 — the mirror class
    from poop.types import multiprocessing_  # noqa: PLC0415 — circular

    return multiprocessing_.TimeoutError


def _ordered(batch: _Batch) -> list[Any]:
    """Every answer in its call's order; the first call's error raised once all are in."""
    answers: list[Any] = [none] * batch.count
    errors: dict[int, BaseException] = {}
    for index, ok, value in batch.answers():
        if ok:
            answers[index] = value
        else:
            errors[index] = value
    if errors:
        raise errors[min(errors)]
    return answers


@final
class IMapIterator(_IteratorBase[Object], name="IMapIterator"):
    """What `imap` and `imap_unordered` answer: each answer, as Python's iterator yields it."""

    __slots__ = ()


def _in_order(batch: _Batch) -> Iterator[Any]:
    waiting: dict[int, tuple[bool, object]] = {}
    nxt = 0
    for index, ok, value in batch.answers():
        waiting[index] = (ok, value)
        while nxt in waiting:
            ok_, value_ = waiting.pop(nxt)
            nxt += 1
            if not ok_:
                raise value_  # ty: ignore[invalid-raise]
            yield value_


def _as_they_come(batch: _Batch) -> Iterator[Any]:
    for _index, ok, value in batch.answers():
        if not ok:
            raise value
        yield value


# --- the pool ----------------------------------------------------------------


def _optional_block(
    value: object, selector: str, role: str
) -> Callable[..., object] | None:
    if _is_absent(value):
        return None
    if callable(value):
        return value
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a block or none, got {article(type(value).__name__)}"
    )


def _a_size(value: object) -> int:
    if _is_absent(value):
        return os.process_cpu_count() or 1  # none where the count is unknown
    size = an_int(value, "Pool", "processes")
    if size < 1:
        raise mirrors.ValueError("Number of processes must be at least 1")
    return size


@final
class Pool(Object, name="Pool"):
    """`multiprocessing.Pool`: `Pool(4).map(lambda n: n * n, range(10))`."""

    __slots__ = (
        "__weakref__",
        "_initargs",
        "_initializer",
        "_pending",
        "_size",
        "_state",
    )

    _initargs: tuple[object, ...]
    _initializer: Callable[..., object] | None
    _pending: list[tuple[_Batch, AsyncResult | None]]
    _size: int
    _state: str

    def __init__(
        self,
        processes: object = None,
        initializer: object = None,
        initargs: object = (),
        maxtasksperchild: object = None,
        context: object = None,
    ) -> None:
        self._size = _a_size(processes)
        self._initializer = _optional_block(initializer, "Pool", "initializer")
        self._initargs = tuple(a_collection(initargs, "Pool"))
        if (
            not _is_absent(maxtasksperchild)
            and an_int(maxtasksperchild, "Pool", "maxtasksperchild") < 1
        ):
            raise mirrors.ValueError("maxtasksperchild must be a positive int or None")
        self._check_context(context)
        self._pending = []
        self._state = _RUN

    @staticmethod
    def _check_context(context: object) -> None:
        from poop.types.multiprocessing_ import _context_of  # noqa: PLC0415 — circular

        method = _context_of(context).get_start_method()
        if method != "fork":
            raise PicklingError(
                f"a {method!r} pool is sent its tasks pickled, and a block does "
                "not pickle — a pool runs its blocks in 'fork' workers, from "
                "Multiprocessing.get_context('fork')"
            )

    # --- sending work ---

    def _batch(
        self, fn: object, calls: list[Call], chunksize: int, selector: str
    ) -> _Batch:
        if self._state != _RUN:
            raise mirrors.ValueError("Pool not running")
        return _Batch(self, a_block(fn, selector, "func"), calls, chunksize)

    def _chunks(self, calls: list[Call], chunksize: object, selector: str) -> int:
        if not _is_absent(chunksize):
            size = an_int(chunksize, selector, "chunksize")
            if size < 1:
                raise mirrors.ValueError(f"Chunksize must be 1+, not {size}")
            return size
        size, extra = divmod(len(calls), self._size * 4)
        return size + 1 if extra else max(size, 1)

    @staticmethod
    def _each(iterable: object, selector: str) -> list[Call]:
        return [((item,), {}) for item in a_collection(iterable, selector)]

    @staticmethod
    def _spread(iterable: object, selector: str) -> list[Call]:
        return [
            (tuple(a_collection(args, selector)), {})
            for args in a_collection(iterable, selector)
        ]

    def map(self, func: object, iterable: object, chunksize: object = None) -> List:
        calls = self._each(iterable, "map")
        return List(
            *_ordered(
                self._batch(func, calls, self._chunks(calls, chunksize, "map"), "map")
            )
        )

    def starmap(self, func: object, iterable: object, chunksize: object = None) -> List:
        calls = self._spread(iterable, "starmap")
        batch = self._batch(
            func, calls, self._chunks(calls, chunksize, "starmap"), "starmap"
        )
        return List(*_ordered(batch))

    def apply(self, func: object, args: object = (), kwds: object = None) -> object:
        call = call_arguments(args, kwds, "apply")
        return _ordered(self._batch(func, [call], 1, "apply"))[0]

    def imap(
        self, func: object, iterable: object, chunksize: object = 1
    ) -> IMapIterator:
        calls = self._each(iterable, "imap")
        batch = self._batch(func, calls, self._chunks(calls, chunksize, "imap"), "imap")
        self._pending.append((batch, None))
        return IMapIterator(_in_order(batch))

    def imap_unordered(
        self, func: object, iterable: object, chunksize: object = 1
    ) -> IMapIterator:
        calls = self._each(iterable, "imap_unordered")
        size = self._chunks(calls, chunksize, "imap_unordered")
        batch = self._batch(func, calls, size, "imap_unordered")
        self._pending.append((batch, None))
        return IMapIterator(_as_they_come(batch))

    def map_async(
        self,
        func: object,
        iterable: object,
        chunksize: object = None,
        callback: object = None,
        error_callback: object = None,
    ) -> AsyncResult:
        calls = self._each(iterable, "map_async")
        batch = self._batch(
            func, calls, self._chunks(calls, chunksize, "map_async"), "map_async"
        )
        return MapResult._collecting(
            batch,
            lambda answers: List(*answers),
            _optional_block(callback, "map_async", "callback"),
            _optional_block(error_callback, "map_async", "error_callback"),
            self,
        )

    def starmap_async(
        self,
        func: object,
        iterable: object,
        chunksize: object = None,
        callback: object = None,
        error_callback: object = None,
    ) -> AsyncResult:
        calls = self._spread(iterable, "starmap_async")
        size = self._chunks(calls, chunksize, "starmap_async")
        batch = self._batch(func, calls, size, "starmap_async")
        return MapResult._collecting(
            batch,
            lambda answers: List(*answers),
            _optional_block(callback, "starmap_async", "callback"),
            _optional_block(error_callback, "starmap_async", "error_callback"),
            self,
        )

    def apply_async(
        self,
        func: object,
        args: object = (),
        kwds: object = None,
        callback: object = None,
        error_callback: object = None,
    ) -> AsyncResult:
        call = call_arguments(args, kwds, "apply_async")
        batch = self._batch(func, [call], 1, "apply_async")
        return ApplyResult._collecting(
            batch,
            lambda answers: answers[0],
            _optional_block(callback, "apply_async", "callback"),
            _optional_block(error_callback, "apply_async", "error_callback"),
            self,
        )

    # --- ending ---

    def close(self) -> NoneClass:
        if self._state == _RUN:
            self._state = _CLOSE
        return none

    def terminate(self) -> NoneClass:
        self._state = _TERMINATE
        for batch, result in self._pending:
            batch.terminate()
            if result is not None:
                result._thread.join()
            else:
                batch.finish()
        self._pending.clear()
        return none

    def join(self) -> NoneClass:
        if self._state == _RUN:
            raise mirrors.ValueError("Pool is still running")
        for batch, result in self._pending:
            if result is not None:
                result._thread.join()
            else:
                batch.finish()
        self._pending.clear()
        return none

    def __enter__(self) -> Pool:
        if self._state != _RUN:
            raise mirrors.ValueError("Pool not running")
        return self

    def __exit__(self, *_exc: object) -> None:
        self.terminate()

    def __str__(self) -> str:
        return f"<multiprocessing.pool.Pool state={self._state} pool_size={self._size}>"
