"""`Multiprocessing`, the injected class that mirrors Python's `multiprocessing` module.

Built as `Threading` is
(`doc/adr/0229-multiprocessing-runs-a-block-in-a-forked-process.md`). A
`Process` runs a block in a child process. Python hands a child the target
in one of two ways: a "fork" child is a copy of the program, block included,
and a "spawn" or "forkserver" child is a fresh interpreter sent the target
pickled. A block is a function of the running program and does not pickle,
so a block runs in a "fork" process; the other two are refused when the
process starts, as Python refuses an object it cannot pickle, in POOP's
words. A program that chooses no method runs in "fork" where the system has
it (`doc/adr/0234-a-process-forks-unless-the-program-chooses-another-method.md`). Values cross between processes through `Queue` and `Pipe`, written
and read as `Pickle` writes and reads them.
"""

import multiprocessing
import multiprocessing.connection
import multiprocessing.context
import multiprocessing.process
import pickle
import queue
import sys
import weakref
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_block, a_buffer_to_fill, an_int, bytes_like
from poop.types._bridge import to_python
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.boolean import Boolean, to_boolean
from poop.types.bytes import Bytes
from poop.types.exceptions import module_mirror
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.pickle_ import PicklingError, dumped, loaded
from poop.types.queue_ import Empty, Full
from poop.types.string import Str
from poop.types.threading_ import a_flag, a_timeout, call_arguments
from poop.types.traceback_ import report
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass


ProcessError = module_mirror(multiprocessing.ProcessError, "Exception")
BufferTooShort = module_mirror(multiprocessing.BufferTooShort, ProcessError)
TimeoutError = module_mirror(multiprocessing.TimeoutError, ProcessError)  # noqa: A001 — the module's own name
AuthenticationError = module_mirror(multiprocessing.AuthenticationError, ProcessError)

_METHODS = ("fork", "spawn", "forkserver")


def _answer[R](fn: Callable[[], R]) -> R:
    """`fn`'s answer, with the module's refusals raised as their mirrors.

    `multiprocessing` refuses a misuse with an `assert`, so its sentences
    (`can only join a started process`) are an `AssertionError`'s, as in
    Python.
    """
    try:
        return fn()
    except multiprocessing.ProcessError as exc:
        reraise_programs_own(exc)
        mirror: Any = {
            multiprocessing.BufferTooShort: BufferTooShort,
            multiprocessing.TimeoutError: TimeoutError,
            multiprocessing.AuthenticationError: AuthenticationError,
        }.get(type(exc), ProcessError)
        raise mirror(*exc.args) from None
    except queue.Empty as caught:
        reraise_programs_own(caught)
        raise Empty() from None
    except queue.Full as caught:
        reraise_programs_own(caught)
        raise Full() from None
    except AssertionError as exc:
        reraise_programs_own(exc)
        raise mirrors.AssertionError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        text = str(exc)
        if text.startswith("Queue <"):
            # CPython names the native queue: `Queue <…Queue object at 0x…> is closed`.
            text = "Queue is closed"
        raise mirrors.ValueError(text) from None
    except OSError as exc:
        reraise_programs_own(exc)
        from poop.types.path_ import _mirrored  # noqa: PLC0415 — circular

        raise _mirrored(exc) from None


def _fork_unless_chosen() -> None:
    """Fix the start method at "fork" where the program chose none and the system forks.

    Python fixes its platform's default ("forkserver" on Linux, "spawn" on
    macOS) the first time a process starts, a queue or lock is built or the
    method is asked for. Both of those send a child its target pickled, and a
    block does not pickle, so under them no program could start a process
    without first choosing "fork". POOP fixes "fork" at the same moments
    instead, so a program that never names a method runs its blocks in
    children, as a Python program runs its functions
    (`doc/adr/0234-a-process-forks-unless-the-program-chooses-another-method.md`).
    A method the program set is kept, as is the platform's default where
    the system has no "fork".
    """
    if (
        multiprocessing.get_start_method(allow_none=True) is None
        and "fork" in multiprocessing.get_all_start_methods()
    ):
        multiprocessing.set_start_method("fork")


def _a_method(value: object, selector: str) -> str:
    raw = value._value if isinstance(value, Str) else None
    if raw in _METHODS:
        return cast("str", raw)
    if isinstance(value, Str):
        raise mirrors.ValueError(f"cannot find context for {raw!r}")
    raise mirrors.TypeError(
        f"#{selector}'s method must be a str, got {article(type(value).__name__)}"
    )


def _flag(value: object, selector: str, role: str) -> bool:
    return a_flag(value, selector, role)


# --- processes ---------------------------------------------------------------

# Every native process POOP built, to its POOP `Process`, so `current_process`
# answers a child the program's own object. A fork copies it into the child.
_OWNERS: weakref.WeakKeyDictionary[multiprocessing.process.BaseProcess, Process] = (
    weakref.WeakKeyDictionary()
)


def _child(process: Process) -> None:
    """What a child process runs: the POOP process's `run`.

    An error is reported in POOP's words and ends the child with status 1,
    as Python's `multiprocessing` reports and ends it. `exit(3)` ends it with
    status 3: Python's process reads the code as a native `int`, and takes
    any other as a message to print.
    """
    try:
        process.run()
    except SystemExit as exc:
        sys.exit(cast("int | str | None", to_python(exc.code)))  # any other is printed
    except BaseException as exc:  # noqa: BLE001 — reported, as Python's child reports it
        sys.stderr.write(f"Process {process._native('run').name}:\n{report(exc)}")
        sys.exit(1)


class Process(Object, name="Process"):
    """`multiprocessing.Process`: a block, or a subclass's `run`, in a child process.

    `target` is called with `args` and `kwargs`. Only a "fork" child can run
    it: the start method is the context's, or for `Multiprocessing.Process`
    the one `set_start_method` chose, read when the process starts, as in
    Python, and "fork" when the program chose none.
    """

    __slots__ = ("__weakref__", "_args", "_kwargs", "_raw", "_target")

    _raw: multiprocessing.process.BaseProcess

    # The start method of the context the class belongs to; none for the
    # default context's.
    _method: str | None = None

    def __init__(  # noqa: PLR0913 — multiprocessing.Process's parameters
        self,
        group: object = None,
        target: object = None,
        name: object = None,
        args: object = (),
        kwargs: object = None,
        *,
        daemon: object = None,
    ) -> None:
        selector = type(self).__name__
        if not _is_absent(group):
            raise mirrors.AssertionError(
                f"#{selector}'s group must be none, got {article(type(group).__name__)}"
            )
        self._target: Callable[..., object] | None = (
            None if _is_absent(target) else a_block(target, selector, param="")
        )
        self._args, self._kwargs = call_arguments(args, kwargs, selector)
        native_class: type[multiprocessing.process.BaseProcess] = (
            multiprocessing.Process
            if self._method is None
            else cast("Any", multiprocessing.get_context(self._method)).Process
        )
        self._raw = native_class(
            target=_child,
            args=(self,),
            name=None if _is_absent(name) else str(name),
            daemon=None if _is_absent(daemon) else _flag(daemon, selector, "daemon"),
        )
        if _is_absent(name):
            # Python names it after its class: `Worker-1`, for a `Worker`.
            number = self._raw.name.removeprefix(type(self._raw).__name__)
            self._raw.name = type(self).__name__ + number
        _OWNERS[self._raw] = self

    @classmethod
    def _of(cls, native: multiprocessing.process.BaseProcess) -> Process:
        owner = _OWNERS.get(native)
        if owner is not None:
            return owner
        process = object.__new__(cls)
        process._raw = native
        process._target = None
        process._args = ()
        process._kwargs = {}
        _OWNERS[native] = process
        return process

    def _native(self, selector: str) -> multiprocessing.process.BaseProcess:
        """The native process, or the refusal for a subclass that never built one."""
        try:
            return self._raw
        except AttributeError as exc:
            reraise_programs_own(exc)
            raise mirrors.RuntimeError(
                f"#{selector} was sent to a {type(self).__name__} whose "
                "initializer never ran — a subclass's initializer must send "
                "the one it inherits"
            ) from None

    def start(self) -> NoneClass:
        native = self._native("start")
        if self._method is None:
            _fork_unless_chosen()
        try:
            _answer(native.start)
        except (pickle.PicklingError, AttributeError, TypeError) as exc:
            reraise_programs_own(exc)
            method = self._method or multiprocessing.get_start_method()
            raise PicklingError(
                f"a {method!r} process is sent its target pickled, and a block "
                "does not pickle — a block runs in a 'fork' process, from "
                "Multiprocessing.get_context('fork')"
            ) from None
        return none

    def run(self) -> NoneClass:
        """Call the target with its arguments, then drop all three, as Python does."""
        target, args, kwargs = self._target, self._args, self._kwargs
        self._target, self._args, self._kwargs = None, (), {}
        if target is not None:
            target(*args, **kwargs)
        return none

    def join(self, timeout: object = None) -> NoneClass:
        native = self._native("join")
        seconds = a_timeout(timeout, "join", None)
        _answer(lambda: native.join(seconds))
        return none

    def is_alive(self) -> Boolean:
        native = self._native("is_alive")
        return to_boolean(_answer(native.is_alive))

    def terminate(self) -> NoneClass:
        _answer(self._native("terminate").terminate)
        return none

    def interrupt(self) -> NoneClass:
        """Sends the process a `SIGINT`, the signal Ctrl+C sends."""
        _answer(self._native("interrupt").interrupt)
        return none

    def kill(self) -> NoneClass:
        _answer(self._native("kill").kill)
        return none

    def close(self) -> NoneClass:
        _answer(self._native("close").close)
        return none

    @property
    def name(self) -> Str:
        return Str(self._native("name").name)

    @name.setter
    def name(self, value: object) -> None:
        self._native("name").name = str(value)

    @property
    def daemon(self) -> Boolean:
        return to_boolean(self._native("daemon").daemon)

    @daemon.setter
    def daemon(self, value: object) -> None:
        flag = _flag(value, "daemon", "value")
        native = self._native("daemon")
        _answer(lambda: setattr(native, "daemon", flag))

    @property
    def pid(self) -> Int | NoneClass:
        found = _answer(lambda: self._native("pid").pid)
        return none if found is None else Int(found)

    ident = pid

    @property
    def exitcode(self) -> Int | NoneClass:
        found = _answer(lambda: self._native("exitcode").exitcode)
        return none if found is None else Int(found)

    @property
    def sentinel(self) -> Int:
        """A descriptor that is ready to read once the process has ended."""
        return Int(_answer(lambda: self._native("sentinel").sentinel))

    @property
    def authkey(self) -> Bytes:
        return Bytes(bytes(self._native("authkey").authkey))

    @authkey.setter
    def authkey(self, value: object) -> None:
        self._native("authkey").authkey = bytes(bytes_like(value, "authkey"))

    def __str__(self) -> str:
        # Python's own, under the class the program sees.
        text = repr(self._native("repr"))
        return f"<{type(self).__name__}{text[text.index(' ') :]}"


@final
class ForkProcess(Process, name="ForkProcess"):
    """A `Process` started by forking: the "fork" context's."""

    __slots__ = ()

    _method = "fork"


@final
class SpawnProcess(Process, name="SpawnProcess"):
    """A `Process` started in a fresh interpreter: the "spawn" context's."""

    __slots__ = ()

    _method = "spawn"


@final
class ForkServerProcess(Process, name="ForkServerProcess"):
    """A `Process` started by a server process: the "forkserver" context's."""

    __slots__ = ()

    _method = "forkserver"


_PROCESSES: dict[str, type[Process]] = {
    "fork": ForkProcess,
    "spawn": SpawnProcess,
    "forkserver": ForkServerProcess,
}


def _process(native: multiprocessing.process.BaseProcess | None) -> Process | NoneClass:
    return none if native is None else Process._of(native)


# --- what crosses between processes -----------------------------------------


@final
class Queue(Object, name="Queue"):
    """`multiprocessing.Queue`: values one process puts and another gets.

    A value is written as `Pickle.dumps` writes it and read back as
    `Pickle.loads` reads it, so it crosses as a POOP value.
    """

    __slots__ = (
        "__weakref__",
        "_raw",
    )

    _raw: Any

    def __init__(self, maxsize: object = 0, *, ctx: object = None) -> None:
        self._raw = _context_of(ctx).Queue(an_int(maxsize, "Queue", "maxsize"))

    def put(
        self, obj: object, block: object = True, timeout: object = None
    ) -> NoneClass:
        data = dumped(obj)
        flag = _flag(block, "put", "block")
        seconds = a_timeout(timeout, "put", None)
        _answer(lambda: self._raw.put(data, flag, seconds))
        return none

    def get(self, block: object = True, timeout: object = None) -> object:
        flag = _flag(block, "get", "block")
        seconds = a_timeout(timeout, "get", None)
        return loaded(_answer(lambda: self._raw.get(flag, seconds)))

    def put_nowait(self, obj: object) -> NoneClass:
        data = dumped(obj)
        _answer(lambda: self._raw.put_nowait(data))
        return none

    def get_nowait(self) -> object:
        return loaded(_answer(self._raw.get_nowait))

    def qsize(self) -> Int:
        return Int(_answer(self._raw.qsize))

    def empty(self) -> Boolean:
        return to_boolean(self._raw.empty())

    def full(self) -> Boolean:
        return to_boolean(self._raw.full())

    def close(self) -> NoneClass:
        self._raw.close()
        return none

    def join_thread(self) -> NoneClass:
        _answer(self._raw.join_thread)
        return none

    def cancel_join_thread(self) -> NoneClass:
        self._raw.cancel_join_thread()
        return none


@final
class JoinableQueue(Object, name="JoinableQueue"):
    """`multiprocessing.JoinableQueue`: a `Queue` whose `join` waits for every `task_done`."""

    __slots__ = ("_queue",)

    def __init__(self, maxsize: object = 0, *, ctx: object = None) -> None:
        self._queue = object.__new__(Queue)
        self._queue._raw = _context_of(ctx).JoinableQueue(
            an_int(maxsize, "JoinableQueue", "maxsize")
        )

    def put(
        self, obj: object, block: object = True, timeout: object = None
    ) -> NoneClass:
        return self._queue.put(obj, block, timeout)

    def get(self, block: object = True, timeout: object = None) -> object:
        return self._queue.get(block, timeout)

    def put_nowait(self, obj: object) -> NoneClass:
        return self._queue.put_nowait(obj)

    def get_nowait(self) -> object:
        return self._queue.get_nowait()

    def qsize(self) -> Int:
        return self._queue.qsize()

    def empty(self) -> Boolean:
        return self._queue.empty()

    def full(self) -> Boolean:
        return self._queue.full()

    def close(self) -> NoneClass:
        return self._queue.close()

    def join_thread(self) -> NoneClass:
        return self._queue.join_thread()

    def cancel_join_thread(self) -> NoneClass:
        return self._queue.cancel_join_thread()

    def task_done(self) -> NoneClass:
        try:
            self._queue._raw.task_done()
        except ValueError as exc:
            # `Queue.Queue`'s sentence: CPython's names the call.
            reraise_programs_own(exc)
            raise mirrors.ValueError(
                "#task_done was sent more times than items were put"
            ) from None
        return none

    def join(self) -> NoneClass:
        self._queue._raw.join()
        return none


@final
class SimpleQueue(Object, name="SimpleQueue"):
    """`multiprocessing.SimpleQueue`: an unbounded queue with `put`, `get` and `empty`."""

    __slots__ = (
        "__weakref__",
        "_raw",
    )

    _raw: Any

    def __init__(self, *, ctx: object = None) -> None:
        self._raw = _context_of(ctx).SimpleQueue()

    def put(self, obj: object) -> NoneClass:
        data = dumped(obj)
        _answer(lambda: self._raw.put(data))
        return none

    def get(self) -> object:
        return loaded(_answer(self._raw.get))

    def empty(self) -> Boolean:
        return to_boolean(_answer(self._raw.empty))

    def close(self) -> NoneClass:
        self._raw.close()
        return none


@final
class Connection(Object, name="Connection"):
    """One end of a `Pipe`: `send` and `recv` carry POOP values, as `Pickle` writes them."""

    __slots__ = ("_raw",)

    _raw: multiprocessing.connection.Connection

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Connection has no constructor — Multiprocessing.Pipe answers two"
        )

    @classmethod
    def _of(cls, native: multiprocessing.connection.Connection) -> Connection:
        end = object.__new__(cls)
        end._raw = native
        return end

    def send(self, obj: object) -> NoneClass:
        data = dumped(obj)
        _answer(lambda: self._raw.send_bytes(data))
        return none

    def recv(self) -> object:
        return loaded(_answer(self._raw.recv_bytes))

    def send_bytes(
        self, buf: object, offset: object = 0, size: object = None
    ) -> NoneClass:
        data = bytes_like(buf, "send_bytes")
        start = an_int(offset, "send_bytes", "offset")
        count = None if _is_absent(size) else an_int(size, "send_bytes", "size")
        _answer(lambda: self._raw.send_bytes(data, start, count))
        return none

    def recv_bytes(self, maxlength: object = None) -> Bytes:
        most = (
            None
            if _is_absent(maxlength)
            else an_int(maxlength, "recv_bytes", "maxlength")
        )
        return Bytes(_answer(lambda: self._raw.recv_bytes(most)))

    def recv_bytes_into(self, buf: object, offset: object = 0) -> Int:
        """Fills `buf` from `offset` on with the bytes sent: how many there are."""
        buffer = a_buffer_to_fill(buf, "recv_bytes_into")
        start = an_int(offset, "recv_bytes_into", "offset")
        return Int(_answer(lambda: self._raw.recv_bytes_into(buffer, start)))

    def fileno(self) -> Int:
        return Int(_answer(self._raw.fileno))

    def poll(self, timeout: object = 0.0) -> Boolean:
        seconds = a_timeout(timeout, "poll", None)
        return to_boolean(_answer(lambda: self._raw.poll(seconds)))

    def close(self) -> NoneClass:
        self._raw.close()
        return none

    @property
    def closed(self) -> Boolean:
        return to_boolean(self._raw.closed)

    @property
    def readable(self) -> Boolean:
        return to_boolean(self._raw.readable)

    @property
    def writable(self) -> Boolean:
        return to_boolean(self._raw.writable)

    def __enter__(self) -> Connection:
        return self

    def __exit__(self, kind: object, error: object, traceback: object) -> None:
        self._raw.close()


# --- locks shared by processes -----------------------------------------------


class _Shared(Object, name="object"):
    """A lock or semaphore of `multiprocessing.synchronize`, entered with `With`."""

    __slots__ = (
        "__weakref__",
        "_raw",
    )

    _raw: Any

    def acquire(self, block: object = True, timeout: object = None) -> Boolean:
        flag = _flag(block, "acquire", "block")
        seconds = a_timeout(timeout, "acquire", None)
        return to_boolean(_answer(lambda: self._raw.acquire(flag, seconds)))

    def release(self) -> NoneClass:
        _answer(self._raw.release)
        return none

    def __enter__(self) -> Boolean:
        return self.acquire()

    def __exit__(self, kind: object, error: object, traceback: object) -> None:
        self.release()

    def __str__(self) -> str:
        return repr(self._raw)


@final
class Lock(_Shared, name="Lock"):
    """`multiprocessing.Lock`: one holder at a time across processes."""

    __slots__ = ()

    def __init__(self, *, ctx: object = None) -> None:
        self._raw = _answer(_context_of(ctx).Lock)

    def locked(self) -> Boolean:
        return to_boolean(self._raw.locked())


@final
class RLock(_Shared, name="RLock"):
    """`multiprocessing.RLock`: a lock its holder may acquire again."""

    __slots__ = ()

    def __init__(self, *, ctx: object = None) -> None:
        self._raw = _answer(_context_of(ctx).RLock)

    def locked(self) -> Boolean:
        return to_boolean(self._raw.locked())


class Semaphore(_Shared, name="Semaphore"):
    """`multiprocessing.Semaphore`: at most `value` holders at a time across processes."""

    __slots__ = ()

    def __init__(self, value: object = 1, *, ctx: object = None) -> None:
        count = an_int(value, type(self).__name__, "value")
        maker = getattr(_context_of(ctx), type(self).__name__)
        self._raw = _answer(lambda: maker(count))

    def get_value(self) -> Int:
        return Int(_answer(self._raw.get_value))


@final
class BoundedSemaphore(Semaphore, name="BoundedSemaphore"):
    """`multiprocessing.BoundedSemaphore`: a `Semaphore` that refuses a release past its value."""

    __slots__ = ()


@final
class Condition(_Shared, name="Condition"):
    """`multiprocessing.Condition`: a lock processes wait on until another notifies them."""

    __slots__ = ()

    def __init__(self, lock: object = None, *, ctx: object = None) -> None:
        if _is_absent(lock):
            native_lock = None
        elif isinstance(lock, (Lock, RLock)):
            native_lock = lock._raw
        else:
            raise mirrors.TypeError(
                "#Condition's lock must be a Lock, an RLock or none, "
                f"got {article(type(lock).__name__)}"
            )
        self._raw = _answer(lambda: _context_of(ctx).Condition(native_lock))

    def wait(self, timeout: object = None) -> Boolean:
        seconds = a_timeout(timeout, "wait", None)
        return to_boolean(_answer(lambda: self._raw.wait(seconds)))

    def wait_for(self, predicate: object = MISSING, timeout: object = None) -> object:
        block = a_block(predicate, "wait_for", param="")
        seconds = a_timeout(timeout, "wait_for", None)
        return _answer(lambda: self._raw.wait_for(block, seconds))

    def notify(self, n: object = 1) -> NoneClass:
        count = an_int(n, "notify", "n")
        _answer(lambda: self._raw.notify(count))
        return none

    def notify_all(self) -> NoneClass:
        _answer(self._raw.notify_all)
        return none


@final
class Event(Object, name="Event"):
    """`multiprocessing.Event`: a flag processes wait on until another sets it."""

    __slots__ = (
        "__weakref__",
        "_raw",
    )

    _raw: Any

    def __init__(self, *, ctx: object = None) -> None:
        self._raw = _answer(_context_of(ctx).Event)

    def is_set(self) -> Boolean:
        return to_boolean(self._raw.is_set())

    def set(self) -> NoneClass:
        self._raw.set()
        return none

    def clear(self) -> NoneClass:
        self._raw.clear()
        return none

    def wait(self, timeout: object = None) -> Boolean:
        seconds = a_timeout(timeout, "wait", None)
        return to_boolean(_answer(lambda: self._raw.wait(seconds)))


@final
class Barrier(Object, name="Barrier"):
    """`multiprocessing.Barrier`: `parties` processes wait until all have arrived."""

    __slots__ = (
        "__weakref__",
        "_raw",
    )

    _raw: Any

    def __init__(
        self,
        parties: object,
        action: object = None,
        timeout: object = None,
        *,
        ctx: object = None,
    ) -> None:
        count = an_int(parties, "Barrier", "parties")
        block = None if _is_absent(action) else a_block(action, "Barrier", param="")
        seconds = a_timeout(timeout, "Barrier", None)
        self._raw = _answer(lambda: _context_of(ctx).Barrier(count, block, seconds))

    def wait(self, timeout: object = None) -> Int:
        from poop.types.threading_ import _natively  # noqa: PLC0415 — the broken barrier's mirror

        seconds = a_timeout(timeout, "wait", None)
        return Int(_natively(lambda: self._raw.wait(seconds)))

    def reset(self) -> NoneClass:
        self._raw.reset()
        return none

    def abort(self) -> NoneClass:
        self._raw.abort()
        return none

    @property
    def parties(self) -> Int:
        return Int(self._raw.parties)

    @property
    def n_waiting(self) -> Int:
        return Int(self._raw.n_waiting)

    @property
    def broken(self) -> Boolean:
        return to_boolean(self._raw.broken)


# --- contexts ----------------------------------------------------------------


def _context_of(ctx: object) -> Any:  # noqa: ANN401 — a native context
    """The native context a queue or lock is built in: the program's default, or `ctx`'s."""
    if _is_absent(ctx):
        _fork_unless_chosen()
        return multiprocessing.get_context()
    if isinstance(ctx, _Context):
        return multiprocessing.get_context(ctx._method)
    raise mirrors.TypeError(
        f"#ctx must be a context, got {article(type(ctx).__name__)}"
    )


def _pipe(duplex: object, ctx: object) -> Tuple:
    flag = _flag(duplex, "Pipe", "duplex")
    first, second = _answer(lambda: _context_of(ctx).Pipe(flag))
    return Tuple(Connection._of(first), Connection._of(second))


class _Context(Object, name="BaseContext"):
    """What `Multiprocessing.get_context` answers: the module, for one start method."""

    __slots__ = ("__weakref__",)

    _method: str

    Process: type[Process]

    ProcessError = ProcessError
    BufferTooShort = BufferTooShort
    TimeoutError = TimeoutError
    AuthenticationError = AuthenticationError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            f"{cls.__name__} has no constructor — "
            "Multiprocessing.get_context answers one"
        )

    def get_start_method(self, allow_none: object = False) -> Str:
        _flag(allow_none, "get_start_method", "allow_none")
        return Str(self._method)

    def get_context(self, method: object = None) -> _Context:
        return MultiprocessingModule.get_context(method)

    def Queue(self, maxsize: object = 0) -> Object:
        return Queue(maxsize, ctx=self)

    def JoinableQueue(self, maxsize: object = 0) -> Object:
        return JoinableQueue(maxsize, ctx=self)

    def SimpleQueue(self) -> Object:
        return SimpleQueue(ctx=self)

    def Pipe(self, duplex: object = True) -> Tuple:
        return _pipe(duplex, self)

    def Lock(self) -> Object:
        return Lock(ctx=self)

    def RLock(self) -> Object:
        return RLock(ctx=self)

    def Semaphore(self, value: object = 1) -> Object:
        return Semaphore(value, ctx=self)

    def BoundedSemaphore(self, value: object = 1) -> Object:
        return BoundedSemaphore(value, ctx=self)

    def Condition(self, lock: object = None) -> Object:
        return Condition(lock, ctx=self)

    def Event(self) -> Object:
        return Event(ctx=self)

    def Barrier(
        self, parties: object, action: object = None, timeout: object = None
    ) -> Object:
        return Barrier(parties, action, timeout, ctx=self)

    def Value(
        self, typecode_or_type: object, *args: object, lock: object = True
    ) -> Object:
        from poop.types import multiprocessing_shared  # noqa: PLC0415 — circular

        return multiprocessing_shared.value(typecode_or_type, args, lock, self)

    def Array(
        self,
        typecode_or_type: object,
        size_or_initializer: object,
        *,
        lock: object = True,
    ) -> Object:
        from poop.types import multiprocessing_shared  # noqa: PLC0415 — circular

        return multiprocessing_shared.array(
            typecode_or_type, size_or_initializer, lock, self
        )

    def RawValue(self, typecode_or_type: object, *args: object) -> Object:
        from poop.types import multiprocessing_shared  # noqa: PLC0415 — circular

        return multiprocessing_shared.raw_value(typecode_or_type, args, self)

    def RawArray(self, typecode_or_type: object, size_or_initializer: object) -> Object:
        from poop.types import multiprocessing_shared  # noqa: PLC0415 — circular

        return multiprocessing_shared.raw_array(
            typecode_or_type, size_or_initializer, self
        )

    def Manager(self) -> Object:
        from poop.types.multiprocessing_manager import manager  # noqa: PLC0415 — circular

        return manager(self)

    def Pool(
        self,
        processes: object = None,
        initializer: object = None,
        initargs: object = (),
        maxtasksperchild: object = None,
    ) -> Object:
        from poop.types.multiprocessing_pool import Pool  # noqa: PLC0415 — circular

        return Pool(processes, initializer, initargs, maxtasksperchild, self)

    def cpu_count(self) -> Int:
        return MultiprocessingModule.cpu_count()

    def current_process(self) -> Process | NoneClass:
        return MultiprocessingModule.current_process()

    def parent_process(self) -> Process | NoneClass:
        return MultiprocessingModule.parent_process()

    def active_children(self) -> List:
        return MultiprocessingModule.active_children()

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class ForkContext(_Context, name="ForkContext"):
    """The "fork" context: a child is a copy of the program, so it runs a block."""

    __slots__ = ()

    _method = "fork"
    Process = ForkProcess


@final
class SpawnContext(_Context, name="SpawnContext"):
    """The "spawn" context: a child is a fresh interpreter sent its target pickled."""

    __slots__ = ()

    _method = "spawn"
    Process = SpawnProcess


@final
class ForkServerContext(_Context, name="ForkServerContext"):
    """The "forkserver" context: a child is forked by a server and sent its target pickled."""

    __slots__ = ()

    _method = "forkserver"
    Process = ForkServerProcess


_CONTEXTS: dict[str, type[_Context]] = {
    "fork": ForkContext,
    "spawn": SpawnContext,
    "forkserver": ForkServerContext,
}


# --- the module --------------------------------------------------------------


@final
class MultiprocessingModule(Object, name="Multiprocessing"):
    """Python's `multiprocessing`, as a class: `Multiprocessing.get_context("fork")`.

    The processes, queues, pipes, locks, contexts and exceptions of Python
    3.15's `multiprocessing.__all__`. `tests/test_types/test_multiprocessing.py`
    holds the class to it, less what ADR 229 leaves out.
    """

    __slots__ = ()

    Process = Process
    ProcessError = ProcessError
    BufferTooShort = BufferTooShort
    TimeoutError = TimeoutError
    AuthenticationError = AuthenticationError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Multiprocessing has no instances — send its functions to the class, "
            'as in Multiprocessing.get_context("fork")'
        )

    @staticmethod
    def get_context(method: object = None) -> _Context:
        if _is_absent(method):
            _fork_unless_chosen()
            name = multiprocessing.get_start_method()
        else:
            name = _a_method(method, "get_context")
        return object.__new__(_CONTEXTS[name])

    @staticmethod
    def get_start_method(allow_none: object = False) -> Str | NoneClass:
        allowed = _flag(allow_none, "get_start_method", "allow_none")
        if not allowed:
            _fork_unless_chosen()
        found = multiprocessing.get_start_method(allowed)
        return none if found is None else Str(found)

    @staticmethod
    def set_start_method(method: object, force: object = False) -> NoneClass:
        flag = _flag(force, "set_start_method", "force")
        name = None if _is_absent(method) else _a_method(method, "set_start_method")
        try:
            multiprocessing.set_start_method(name, flag)
        except RuntimeError as exc:
            reraise_programs_own(exc)
            raise mirrors.RuntimeError(str(exc)) from None
        return none

    @staticmethod
    def get_all_start_methods() -> List:
        return List(*(Str(m) for m in multiprocessing.get_all_start_methods()))

    @staticmethod
    def cpu_count() -> Int:
        return Int(_answer(multiprocessing.cpu_count))

    @staticmethod
    def current_process() -> Process | NoneClass:
        return _process(multiprocessing.current_process())

    @staticmethod
    def parent_process() -> Process | NoneClass:
        return _process(multiprocessing.parent_process())

    @staticmethod
    def active_children() -> List:
        return List(*(Process._of(p) for p in multiprocessing.active_children()))

    @staticmethod
    def freeze_support() -> NoneClass:
        multiprocessing.freeze_support()
        return none

    @staticmethod
    def Queue(maxsize: object = 0) -> Object:
        return Queue(maxsize)

    @staticmethod
    def JoinableQueue(maxsize: object = 0) -> Object:
        return JoinableQueue(maxsize)

    @staticmethod
    def SimpleQueue() -> Object:
        return SimpleQueue()

    @staticmethod
    def Pipe(duplex: object = True) -> Tuple:
        return _pipe(duplex, None)

    @staticmethod
    def Lock() -> Object:
        return Lock()

    @staticmethod
    def RLock() -> Object:
        return RLock()

    @staticmethod
    def Semaphore(value: object = 1) -> Object:
        return Semaphore(value)

    @staticmethod
    def BoundedSemaphore(value: object = 1) -> Object:
        return BoundedSemaphore(value)

    @staticmethod
    def Condition(lock: object = None) -> Object:
        return Condition(lock)

    @staticmethod
    def Event() -> Object:
        return Event()

    @staticmethod
    def Barrier(
        parties: object, action: object = None, timeout: object = None
    ) -> Object:
        return Barrier(parties, action, timeout)

    @staticmethod
    def Value(typecode_or_type: object, *args: object, lock: object = True) -> Object:
        from poop.types import multiprocessing_shared  # noqa: PLC0415 — circular

        return multiprocessing_shared.value(typecode_or_type, args, lock)

    @staticmethod
    def Array(
        typecode_or_type: object, size_or_initializer: object, *, lock: object = True
    ) -> Object:
        from poop.types import multiprocessing_shared  # noqa: PLC0415 — circular

        return multiprocessing_shared.array(typecode_or_type, size_or_initializer, lock)

    @staticmethod
    def RawValue(typecode_or_type: object, *args: object) -> Object:
        from poop.types import multiprocessing_shared  # noqa: PLC0415 — circular

        return multiprocessing_shared.raw_value(typecode_or_type, args)

    @staticmethod
    def RawArray(typecode_or_type: object, size_or_initializer: object) -> Object:
        from poop.types import multiprocessing_shared  # noqa: PLC0415 — circular

        return multiprocessing_shared.raw_array(typecode_or_type, size_or_initializer)

    @staticmethod
    def Manager() -> Object:
        from poop.types.multiprocessing_manager import manager  # noqa: PLC0415 — circular

        return manager()

    @staticmethod
    def Pool(
        processes: object = None,
        initializer: object = None,
        initargs: object = (),
        maxtasksperchild: object = None,
        context: object = None,
    ) -> Object:
        from poop.types.multiprocessing_pool import Pool  # noqa: PLC0415 — circular

        return Pool(processes, initializer, initargs, maxtasksperchild, context)
