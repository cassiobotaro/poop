"""`Threading`, the injected class that mirrors Python's `threading` module.

Built as `Queue` is
(`doc/adr/0227-threading-runs-a-program-s-blocks-on-threads.md`): the class
holds the module's classes, functions and constants under Python's names. A
`Thread` runs a block, or a subclass's own `run`, on a native thread, and every
value the block is handed is a POOP value. The locks, the condition and the
semaphores are entered with `With`, as Python enters them with `with`.

An error a thread's `run` raises reaches `Threading.excepthook`, which prints
it as the uncaught report prints a program's, and a program may replace the
hook with a block of its own, as it assigns `threading.excepthook` in Python.

The tracing and profiling hooks (`settrace`, `setprofile` and their kin) are
left out: they hand a program the interpreter's frames.
"""

import sys
import threading
import weakref
from typing import TYPE_CHECKING, Any, ClassVar, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_block, a_collection, a_number, an_int
from poop.types._bridge import to_poop
from poop.types._conversion import seconds_of
from poop.types._hooked import begun, crossing, past
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._program_threads import ProgramThread
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent, as_flag
from poop.types.block import Block
from poop.types.boolean import Boolean, to_boolean, true
from poop.types.contextvars_ import Context
from poop.types.dict import Dict
from poop.types.error import Error
from poop.types.exceptions import module_mirror, poop_class_of
from poop.types.float import Float
from poop.types.list import List
from poop.types.mapping_proxy import entries_of
from poop.types.meta import PoopMeta
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.traceback_ import report
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from poop.types.int import Int
    from poop.types.none import NoneClass


BrokenBarrierError = module_mirror(threading.BrokenBarrierError, "RuntimeError")


def a_flag(value: object, selector: str, role: str) -> bool:
    """A `bool` argument such as `blocking` or `daemon`, or POOP's refusal.

    None is false, as Python reads it there.
    """
    if _is_absent(value):
        return False
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def a_wait(value: object, selector: str) -> int | float:
    """The seconds behind any real number, or POOP's refusal."""
    seconds = seconds_of(value)
    return a_number(value, selector, real=True) if seconds is MISSING else seconds


def a_timeout(value: object, selector: str, absent: float | None) -> float | None:
    """Seconds to wait, `absent` for none, or POOP's refusal.

    The range is the native's to check, so a negative or too large timeout
    is refused where Python refuses it, in its own sentence.
    """
    if _is_absent(value):
        return absent
    return a_wait(value, selector)


def call_arguments(
    args: object, kwargs: object, selector: str
) -> tuple[tuple[object, ...], dict[str, object]]:
    """What a block is called with: `args` and `kwargs`, as Python's call spreads them.

    The values reach the block untouched; each keyword names a parameter, so
    it is a `str`.
    """
    positional = () if _is_absent(args) else tuple(a_collection(args, selector))
    if _is_absent(kwargs):
        return positional, {}
    entries = entries_of(kwargs)
    if entries is None:
        raise mirrors.TypeError(
            f"#{selector}'s kwargs must be a dict, got {article(type(kwargs).__name__)}"
        )
    keywords: dict[str, object] = {}
    for key, item in entries.items():
        if not isinstance(key, Str):
            raise mirrors.TypeError(
                f"#{selector}'s kwargs must name parameters with a str, "
                f"got {article(type(key).__name__)}"
            )
        keywords[key._value] = item
    return positional, keywords


def _as_mirror(exc: Exception) -> Exception:
    """A native refusal of the module raised as its mirror.

    The sentences name no call and no operator (`release unlocked lock`,
    `cannot join current thread`), so only the class changes, but for an
    overflow's.
    """
    if isinstance(exc, threading.BrokenBarrierError):
        return BrokenBarrierError(*exc.args)
    if isinstance(exc, OverflowError):
        # Only a timeout overflows, and CPython names its C clock type.
        return mirrors.OverflowError(
            "timeout is longer than Threading.TIMEOUT_MAX seconds"
        )
    if isinstance(exc, ValueError):
        return mirrored_value_error(exc)
    return mirrors.RuntimeError(str(exc))


def _natively[R](fn: Callable[[], R]) -> R:
    try:
        return fn()
    except (RuntimeError, ValueError, OverflowError) as exc:
        reraise_programs_own(exc)
        raise _as_mirror(exc) from None


# --- threads ---------------------------------------------------------------


class _Running(ProgramThread):
    """The native thread a POOP `Thread` runs on: its `run` is the wrapper's.

    An error the wrapper's `run` raises is handed to `Threading.excepthook`
    here, as `threading` hands it to its own hook, so the hook is given POOP
    values, `SystemExit` among them: it is Python's own hook that lets one end
    the thread in silence, and a hook the program sets is told of it.
    """

    def __init__(
        self, owner: Thread, name: str | None, daemon: bool | None, context: object
    ) -> None:
        super().__init__(name=name, daemon=daemon, context=cast("Any", context))
        self.owner = owner

    def run(self) -> None:
        try:
            self.owner.run()
        except BaseException as exc:  # noqa: BLE001 — every error reaches the hook, as in Python
            _invoke_excepthook(exc, self.owner)


# The POOP `Thread` answering for a native thread POOP did not start: the main
# thread, and any a Python caller started. Weak, so a finished thread is not
# kept alive by the answer `enumerate` once gave for it.
_FOREIGN: weakref.WeakKeyDictionary[threading.Thread, Thread] = (
    weakref.WeakKeyDictionary()
)
_FOREIGN_LOCK = threading.Lock()


def _thread_of(native: threading.Thread) -> Thread:
    if isinstance(native, _Running):
        return native.owner
    with _FOREIGN_LOCK:
        found = _FOREIGN.get(native)
        if found is None:
            found = Thread._of(native)
            _FOREIGN[native] = found
        return found


class Thread(Object, name="Thread"):
    """`threading.Thread`: a block, or a subclass's `run`, on a thread of its own.

    `target` is called with `args` and `kwargs`, the POOP values the program
    gave. The default name is `threading`'s, `Thread-1` and on; Python adds
    the target function's name, and a block has none.
    """

    __slots__ = ("__weakref__", "_args", "_kwargs", "_raw", "_target")

    _raw: threading.Thread

    def __init__(  # noqa: PLR0913 — threading.Thread's parameters
        self,
        group: object = None,
        target: object = None,
        name: object = None,
        args: object = (),
        kwargs: object = None,
        *,
        daemon: object = None,
        context: object = None,
    ) -> None:
        if not _is_absent(group):
            raise mirrors.AssertionError(
                f"#Thread's group must be none, got {article(type(group).__name__)}"
            )
        self._target: Callable[..., object] | None = (
            None if _is_absent(target) else a_block(target, "Thread", param="")
        )
        self._args, self._kwargs = call_arguments(args, kwargs, "Thread")
        self._raw = _Running(
            self,
            None if _is_absent(name) else str(name),
            None if _is_absent(daemon) else a_flag(daemon, "Thread", "daemon"),
            _a_context(context),
        )

    @classmethod
    def _of(cls, native: threading.Thread) -> Thread:
        thread = object.__new__(cls)
        thread._raw = native
        thread._target = None
        thread._args = ()
        thread._kwargs = {}
        return thread

    def _native(self, selector: str) -> threading.Thread:
        """The native thread, or the refusal for a subclass that never built one."""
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
        _natively(native.start)
        return none

    def run(self) -> NoneClass:
        """Call the target with its arguments, then drop all three.

        Dropped as Python drops them, so a finished thread does not keep its
        block and the values it was handed alive.
        """
        target, args, kwargs = self._target, self._args, self._kwargs
        self._target, self._args, self._kwargs = None, (), {}
        if target is not None:
            target(*args, **kwargs)
        return none

    def join(self, timeout: object = None) -> NoneClass:
        native = self._native("join")
        seconds = a_timeout(timeout, "join", None)
        _natively(lambda: native.join(seconds))
        return none

    def is_alive(self) -> Boolean:
        return to_boolean(self._native("is_alive").is_alive())

    @property
    def name(self) -> Str:
        return Str(self._native("name").name)

    @name.setter
    def name(self, value: object) -> None:
        self._native("name").name = str(value)

    @property
    def ident(self) -> Int | NoneClass:
        return cast("Int | NoneClass", to_poop(self._native("ident").ident))

    @property
    def native_id(self) -> Int | NoneClass:
        return cast("Int | NoneClass", to_poop(self._native("native_id").native_id))

    @property
    def daemon(self) -> Boolean:
        return to_boolean(self._native("daemon").daemon)

    @daemon.setter
    def daemon(self, value: object) -> None:
        flag = a_flag(value, "daemon", "value")
        native = self._native("daemon")
        _natively(lambda: setattr(native, "daemon", flag))

    def __str__(self) -> str:
        # Python's own, under the class the program sees: `threading` writes
        # it from the native's class name and state.
        text = repr(self._native("repr"))
        return f"<{type(self).__name__}{text[text.index('(') :]}"


def _a_context(value: object) -> object:
    if _is_absent(value):
        return None
    if isinstance(value, Context):
        return value._native
    raise mirrors.TypeError(
        f"#Thread's context must be a Context or none, "
        f"got {article(type(value).__name__)}"
    )


class Timer(Thread, name="Timer"):
    """`threading.Timer`: a block called once, after `interval` seconds, unless cancelled."""

    __slots__ = ("_finished", "_function", "_interval")

    _kept_on_the_object: ClassVar[frozenset[str]] = frozenset(
        {"args", "finished", "function", "interval", "kwargs"}
    )

    def __init__(
        self,
        interval: object = MISSING,
        function: object = MISSING,
        args: object = None,
        kwargs: object = None,
    ) -> None:
        Thread.__init__(self)
        if interval is MISSING:
            raise mirrors.TypeError("#Timer expects an interval, got nothing")
        a_wait(interval, "Timer")
        self._interval = interval
        self._function = a_block(function, "Timer", param="")
        self._args, self._kwargs = call_arguments(args, kwargs, "Timer")
        self._finished = Event()

    def cancel(self) -> NoneClass:
        self._finished.set()
        return none

    def run(self) -> NoneClass:
        finished = self._finished._native
        finished.wait(a_wait(self._interval, "Timer"))
        if not finished.is_set():
            self._function(*self._args, **self._kwargs)
        finished.set()
        return none

    @property
    def interval(self) -> object:
        return self._interval

    @property
    def function(self) -> object:
        return self._function

    @property
    def args(self) -> Tuple:
        return Tuple(*cast("tuple[Object, ...]", self._args))

    @property
    def kwargs(self) -> Dict:
        return Dict._wrapping(
            {Str(k): cast("Object", v) for k, v in self._kwargs.items()}
        )

    @property
    def finished(self) -> Event:
        return self._finished


# --- the error hook ----------------------------------------------------------


@final
class ExceptHookArgs(Tuple, name="ExceptHookArgs"):
    """What `Threading.excepthook` is handed: `exc_type`, `exc_value`,
    `exc_traceback` and `thread`, as Python's structure of four fields.

    The kind is the class a `Try` handler matches, the value the `Error` it is
    given, and the traceback none, as `With` hands an exit: a traceback is
    the interpreter's own.
    """

    __slots__ = ()

    def __init__(self, fields: object = MISSING) -> None:
        if fields is MISSING:
            raise mirrors.TypeError(
                "#ExceptHookArgs expects its four fields, got nothing"
            )
        items = tuple(a_collection(fields, "ExceptHookArgs"))
        if len(items) != 4:
            raise mirrors.TypeError(
                f"#ExceptHookArgs expects four fields, got {len(items)}"
            )
        super().__init__(*items)

    @classmethod
    def _caught(cls, exc: BaseException, thread: Thread | NoneClass) -> ExceptHookArgs:
        return cls(Tuple(cast("Object", poop_class_of(exc)), Error(exc), none, thread))

    @property
    def exc_type(self) -> object:
        return self._items[0]

    @property
    def exc_value(self) -> object:
        return self._items[1]

    @property
    def exc_traceback(self) -> object:
        return self._items[2]

    @property
    def thread(self) -> object:
        return self._items[3]

    def __str__(self) -> str:
        return (
            f"{type(self).__name__}(exc_type={self.exc_type!r}, "
            f"exc_value={self.exc_value!r}, exc_traceback={self.exc_traceback!r}, "
            f"thread={self.thread!r})"
        )

    def __repr__(self) -> str:
        return str(self)


def _default_excepthook(args: object) -> NoneClass:
    """Print a thread's error on standard error, as Python's hook prints it."""
    if not isinstance(args, ExceptHookArgs):
        raise mirrors.TypeError(
            f"#excepthook expects an ExceptHookArgs, got {article(type(args).__name__)}"
        )
    if args.exc_type is mirrors.SystemExit:
        return none
    thread = args.thread
    name = thread.name if isinstance(thread, Thread) else threading.get_ident()
    value = args.exc_value
    text = (
        report(value._exception)
        if isinstance(value, Error)
        else f"{cast('type', args.exc_type).__name__}\n"
    )
    sys.stderr.write(f"Exception in thread {name}:\n{text}")
    sys.stderr.flush()
    return none


def _invoke_excepthook(exc: BaseException, thread: Thread) -> None:
    hook = cast("Callable[[object], object]", ThreadingModule.excepthook)
    try:
        hook(ExceptHookArgs._caught(exc, thread))
    except BaseException as failed:  # noqa: BLE001 — reported, as Python reports a failing hook
        sys.stderr.write(f"Exception in Threading.excepthook:\n{report(failed)}")
        sys.stderr.flush()


# --- locks -------------------------------------------------------------------


class _Acquirable(Object, name="object"):
    """What the locks, the condition and the semaphores share: `acquire`,
    `release`, and the context manager protocol `With` enters.

    Entering acquires and answers `True`, as Python's `with lock as held`
    binds `True`; leaving releases.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any

    # Python's default for `acquire`'s `timeout`: -1, wait forever, for a
    # lock; none for a semaphore.
    _forever: float | None = -1

    def acquire(self, blocking: object = True, timeout: object = None) -> Boolean:
        flag = a_flag(blocking, "acquire", "blocking")
        seconds = a_timeout(timeout, "acquire", self._forever)
        return to_boolean(_natively(lambda: self._native.acquire(flag, seconds)))

    def release(self) -> NoneClass:
        _natively(self._native.release)
        return none

    # Python's own acquire and release, past a subclass's.
    def __enter__(self) -> Boolean:
        _natively(self._native.acquire)
        return true

    def __exit__(self, kind: object, error: object, traceback: object) -> None:
        _natively(self._native.release)


@final
class Lock(_Acquirable, name="lock"):
    """`threading.Lock`: one holder at a time, released by any thread."""

    __slots__ = ()

    def __init__(self) -> None:
        self._native = threading.Lock()

    def locked(self) -> Boolean:
        return to_boolean(self._native.locked())


@final
class RLock(_Acquirable, name="RLock"):
    """`threading.RLock`: a lock its holder may acquire again, and must release as often."""

    __slots__ = ()

    def __init__(self) -> None:
        self._native = threading.RLock()

    def locked(self) -> Boolean:
        return to_boolean(self._native.locked())


# `wait_for` waits again and again, and `notify_all` notifies as many as wait.
_HOOKS = {name: crossing(name) for name in ("notify", "notify_all", "wait")}


@final
class Condition(_Acquirable, name="Condition"):
    """`threading.Condition`: a lock that threads wait on until another notifies them."""

    __slots__ = ()

    def __init__(self, lock: object = None) -> None:
        if _is_absent(lock):
            begun(self, threading.Condition, _HOOKS)()
        elif isinstance(lock, (Lock, RLock)):
            begun(self, threading.Condition, _HOOKS)(lock._native)
        else:
            raise mirrors.TypeError(
                "#Condition's lock must be a Lock, an RLock or none, "
                f"got {article(type(lock).__name__)}"
            )

    def locked(self) -> Boolean:
        return to_boolean(_natively(self._native.locked))

    def wait(self, timeout: object = None) -> Boolean:
        seconds = a_timeout(timeout, "wait", None)
        return to_boolean(_natively(lambda: past(self._native).wait(seconds)))

    def wait_for(self, predicate: object = MISSING, timeout: object = None) -> object:
        """Wait until the block answers true, and answer what it last answered."""
        block = a_block(predicate, "wait_for", param="")
        seconds = a_timeout(timeout, "wait_for", None)
        return _natively(lambda: past(self._native).wait_for(block, seconds))

    def notify(self, n: object = MISSING) -> NoneClass:
        count = 1 if n is MISSING else an_int(n, "notify", "n")
        _natively(lambda: past(self._native).notify(count))
        return none

    def notify_all(self) -> NoneClass:
        _natively(past(self._native).notify_all)
        return none


# Leaving a block releases.
_RELEASED = {"release": crossing("release")}


class Semaphore(_Acquirable, name="Semaphore"):
    """`threading.Semaphore`: at most `value` holders at a time."""

    __slots__ = ()

    _forever = None
    _NATIVE: type[threading.Semaphore] = threading.Semaphore

    def __init__(self, value: object = MISSING) -> None:
        count = 1 if value is MISSING else an_int(value, type(self).__name__, "value")
        _natively(lambda: begun(self, self._NATIVE, _RELEASED)(count))

    def release(self, n: object = MISSING) -> NoneClass:
        count = 1 if n is MISSING else an_int(n, "release", "n")
        _natively(lambda: past(self._native).release(count))
        return none

    def __exit__(self, kind: object, error: object, traceback: object) -> None:
        # Python's leaves through `release`, an override's included.
        self.release()


@final
class BoundedSemaphore(Semaphore, name="BoundedSemaphore"):
    """`threading.BoundedSemaphore`: a `Semaphore` that refuses a release past its initial value."""

    __slots__ = ()

    _NATIVE = threading.BoundedSemaphore


_EVENT = {"is_set": crossing("is_set")}


@final
class Event(Object, name="Event"):
    """`threading.Event`: a flag threads wait on until another sets it."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(self) -> None:
        begun(self, threading.Event, _EVENT)()

    def is_set(self) -> Boolean:
        return to_boolean(past(self._native).is_set())

    def set(self) -> NoneClass:
        self._native.set()
        return none

    def clear(self) -> NoneClass:
        self._native.clear()
        return none

    def wait(self, timeout: object = None) -> Boolean:
        seconds = a_timeout(timeout, "wait", None)
        return to_boolean(_natively(lambda: self._native.wait(seconds)))


@final
class Barrier(Object, name="Barrier"):
    """`threading.Barrier`: threads wait until `parties` of them have arrived.

    `action`, when given, is a block one of them calls before all go on.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(
        self, parties: object = MISSING, action: object = None, timeout: object = None
    ) -> None:
        if parties is MISSING:
            raise mirrors.TypeError("#Barrier expects parties, got nothing")
        count = an_int(parties, "Barrier", "parties")
        block = None if _is_absent(action) else a_block(action, "Barrier", param="")
        seconds = a_timeout(timeout, "Barrier", None)
        self._native = _natively(
            lambda: threading.Barrier(
                count, cast("Callable[[], None] | None", block), seconds
            )
        )

    def wait(self, timeout: object = None) -> Int:
        seconds = a_timeout(timeout, "wait", None)
        return to_poop(_natively(lambda: self._native.wait(seconds)))

    def reset(self) -> NoneClass:
        _natively(self._native.reset)
        return none

    def abort(self) -> NoneClass:
        _natively(self._native.abort)
        return none

    @property
    def parties(self) -> Int:
        return to_poop(self._native.parties)

    @property
    def n_waiting(self) -> Int:
        return to_poop(self._native.n_waiting)

    @property
    def broken(self) -> Boolean:
        return to_boolean(self._native.broken)


class Local(Object, threading.local, name="local"):
    """`threading.local`: attributes each thread sees its own value of.

    `threading`'s own class underneath, so a subclass's initializer runs
    again, with the arguments it was built with, in each thread that first
    reads it, as in Python.
    """

    # `threading.local` keeps each thread's attributes itself, so a slot-less
    # class here would only add a dict no thread reads.
    __slots__ = ()


# --- iterators shared by threads ---------------------------------------------


@final
class SerializeIterator(
    _IteratorBase[Object], name="serialize_iterator", iterating="the collection"
):
    """`threading.serialize_iterator`: an iterator threads take turns to advance.

    Every step, `has_next`'s look ahead included, holds one lock, so two
    threads never take the same element or skip one.
    """

    __slots__ = ("_lock",)

    def __init__(self, iterable: object = MISSING) -> None:
        if iterable is MISSING:
            raise mirrors.TypeError(
                "#serialize_iterator expects a collection, got nothing"
            )
        super().__init__(a_collection(iterable, "serialize_iterator"))
        self._lock = threading.RLock()

    def has_next(self) -> Boolean:
        with self._lock:
            return super().has_next()

    def next(self, default: object = MISSING) -> object:
        with self._lock:
            return super().next() if default is MISSING else super().next(default)

    def __next__(self) -> Object:
        with self._lock:
            return super().__next__()


@final
class _Tee(_IteratorBase[Object], name="concurrent_tee", iterating="the collection"):
    """One of the iterators `concurrent_tee` answers."""

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "concurrent_tee has no constructor — Threading.concurrent_tee answers one"
        )

    @classmethod
    def _of(cls, native: Iterator[Object]) -> _Tee:
        made = object.__new__(cls)
        _IteratorBase.__init__(made, native)
        return made


# --- the module ----------------------------------------------------------------


class _ThreadingMeta(PoopMeta):
    """`Threading`'s class: it lets a program replace `excepthook`, and nothing else.

    Python's hook is a module attribute a program assigns; every other
    message of a builtin class stays refused.
    """

    def __setattr__(cls, name: str, value: object) -> None:  # noqa: N805 — a metaclass method
        if name != "excepthook":
            super().__setattr__(name, value)
            return
        hook = (
            _default_excepthook
            if _is_absent(value)
            else a_block(value, "excepthook", param="args")
        )
        type.__setattr__(cls, name, staticmethod(hook))


@final
class ThreadingModule(Object, name="Threading", metaclass=_ThreadingMeta):
    """Python's `threading`, as a class: `Threading.Thread(target=lambda: …)`.

    Every name in Python 3.15's `threading.__all__` but the six tracing and
    profiling hooks. `tests/test_types/test_threading.py` holds the class to
    that list.
    """

    __slots__ = ()

    Thread = Thread
    Timer = Timer
    Lock = Lock
    RLock = RLock
    Condition = Condition
    Semaphore = Semaphore
    BoundedSemaphore = BoundedSemaphore
    Event = Event
    Barrier = Barrier
    local = Local
    ExceptHookArgs = ExceptHookArgs
    serialize_iterator = SerializeIterator
    # `threading.ThreadError` is `RuntimeError` itself.
    ThreadError = mirrors.RuntimeError
    BrokenBarrierError = BrokenBarrierError
    TIMEOUT_MAX = Float(threading.TIMEOUT_MAX)

    excepthook = staticmethod(_default_excepthook)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Threading has no instances — send its functions to the class, "
            "as in Threading.current_thread()"
        )

    @staticmethod
    def current_thread() -> Thread:
        return _thread_of(threading.current_thread())

    @staticmethod
    def main_thread() -> Thread:
        return _thread_of(threading.main_thread())

    @staticmethod
    def enumerate() -> List:
        return List(*(_thread_of(native) for native in threading.enumerate()))

    @staticmethod
    def active_count() -> Int:
        return to_poop(threading.active_count())

    @staticmethod
    def get_ident() -> Int:
        return to_poop(threading.get_ident())

    @staticmethod
    def get_native_id() -> Int:
        return to_poop(threading.get_native_id())

    @staticmethod
    def stack_size(size: object = MISSING) -> Int:
        if size is MISSING:
            return to_poop(threading.stack_size())
        raw = an_int(size, "stack_size", "size")
        return to_poop(_natively(lambda: threading.stack_size(raw)))

    @staticmethod
    def concurrent_tee(iterable: object = MISSING, n: object = MISSING) -> Tuple:
        if iterable is MISSING:
            raise mirrors.TypeError("#concurrent_tee expects a collection, got nothing")
        source = a_collection(iterable, "concurrent_tee")
        count = 2 if n is MISSING else an_int(n, "concurrent_tee", "n")
        natives = _natively(lambda: threading.concurrent_tee(source, count))
        return Tuple(*(_Tee._of(native) for native in natives))

    @staticmethod
    def synchronized_iterator(func: object = MISSING) -> Block[..., SerializeIterator]:
        """A block answering what `func` answers, as a `serialize_iterator`."""
        block = a_block(func, "synchronized_iterator", param="")

        def serialized(*args: object, **kwargs: object) -> SerializeIterator:
            return SerializeIterator(block(*args, **kwargs))

        return Block(serialized)
