import asyncio
from inspect import isawaitable
from typing import TYPE_CHECKING, Never, Self, cast, final

# `logging_` for its effect: `asyncio` reports a task nobody awaited through
# `logging`, whose handler of last resort is POOP's once that module is loaded.
from poop.types import (
    logging_,  # noqa: F401
    mirrors,
)
from poop.types._argument import a_collection
from poop.types._bridge import to_python
from poop.types._conversion import seconds_of
from poop.types._iterator_base import _IteratorBase
from poop.types._message import describe_operand
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent, as_flag
from poop.types.async_future import (
    Future,
    Task,
    a_future,
    answered,
    awaitable_of,
    coroutine_of,
    new_task,
    require_loop,
    wrap,
)
from poop.types.async_generator import walk
from poop.types.async_queue import LifoQueue, PriorityQueue, Queue
from poop.types.async_streams import (
    IncompleteReadError,
    LimitOverrunError,
    Server,
    StreamReader,
    StreamWriter,
    open_connection,
    open_unix_connection,
    start_server,
    start_unix_server,
)
from poop.types.async_subprocess import (
    AsyncSubprocess,
    create_subprocess_exec,
    create_subprocess_shell,
)
from poop.types.async_sync import (
    Barrier,
    BoundedSemaphore,
    Condition,
    Event,
    Lock,
    Semaphore,
)
from poop.types.block import _require_block
from poop.types.coroutine import Coroutine, discard
from poop.types.error import Error
from poop.types.exceptions import module_mirror
from poop.types.float import Float
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import NoneClass, none
from poop.types.object import Object
from poop.types.set import Set
from poop.types.string import Str
from poop.types.task_group import TaskGroup
from poop.types.timeout import Timeout
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Awaitable, Iterable, Iterator

    from poop.types.boolean import Boolean


def _awaitable(value: object, selector: str, expected: str) -> Awaitable[Object]:
    """`value`, or the refusal naming the message it was handed to."""
    if not isawaitable(value):
        raise mirrors.TypeError(
            f"#{selector} expects {expected}, got {describe_operand(value)}"
        )
    return value


def _loop_is_running() -> bool:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True


def _a_delay(value: object, selector: str, role: str) -> float | None:
    """A timeout in seconds, or `None` for none."""
    if _is_absent(value):
        return None
    raw = seconds_of(value)
    if raw is MISSING:
        raise mirrors.TypeError(
            f"#{selector}'s {role} must be a number or none, "
            f"got {describe_operand(value)}"
        )
    return raw


# The exceptions `asyncio` defines that a program meets through what `Async`
# answers. Each is reached as an attribute of `Async`, as Python reaches it
# through the module.
InvalidStateError = module_mirror(asyncio.InvalidStateError, "Exception")
QueueEmpty = module_mirror(asyncio.QueueEmpty, "Exception")
QueueFull = module_mirror(asyncio.QueueFull, "Exception")
QueueShutDown = module_mirror(asyncio.QueueShutDown, "Exception")
BrokenBarrierError = module_mirror(asyncio.BrokenBarrierError, "RuntimeError")

_RETURN_WHEN = ("FIRST_COMPLETED", "FIRST_EXCEPTION", "ALL_COMPLETED")


class _AsCompleted(_IteratorBase[Coroutine], name="as_completed"):
    """What `Async.as_completed` answers: one coroutine per awaitable, each
    answering the next value to finish."""

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "as_completed has no constructor — Async.as_completed answers one"
        )

    @classmethod
    def _of(cls, answers: Iterable[Coroutine]) -> Self:
        made = object.__new__(cls)
        _IteratorBase.__init__(made, answers)
        return made


def _answers(natives: object) -> Iterator[Coroutine]:
    for native in cast("list[object]", natives):
        yield Coroutine._of(answered(cast("Awaitable[object]", native)))


async def _wait(
    natives: set[asyncio.Future[object]], timeout: float | None, return_when: str
) -> Tuple:
    done, pending = await asyncio.wait(
        natives, timeout=timeout, return_when=return_when
    )
    return Tuple(Set(*map(wrap, done)), Set(*map(wrap, pending)))


async def _sleep(delay: float, result: object) -> object:
    return await asyncio.sleep(delay, result)


def _flag(value: object, selector: str, role: str) -> bool:
    flag = as_flag(value)
    if flag is None:
        raise mirrors.TypeError(
            f"#{selector}'s {role} must be a bool, got {describe_operand(value)}"
        )
    return flag


async def _gather(
    awaitables: tuple[Awaitable[Object], ...], *, return_exceptions: bool
) -> List:
    if not return_exceptions:
        return List(*await asyncio.gather(*awaitables))
    # A failure is one of the answers, as POOP's: what a handler is handed.
    return List(
        *(
            Error(answer) if isinstance(answer, BaseException) else answer
            for answer in await asyncio.gather(*awaitables, return_exceptions=True)
        )
    )


@final
class Async(Object, name="Async"):
    """Runs and combines coroutines: Smalltalk's `Processor`, as a class.

    Named after the keyword, as `Try` and `With` are, and holding only what
    running a coroutine needs
    (`doc/adr/0077-async-runs-coroutines-named-after-the-keyword-not-the-module.md`).
    Each message checks its arguments' kinds when it is sent, before any
    coroutine exists, so a wrong kind fails on the line that wrote it.
    """

    __slots__ = ()

    # Python's classes and constants, as attributes, as in the module.
    Future = Future
    Task = Task
    Lock = Lock
    Event = Event
    Condition = Condition
    Semaphore = Semaphore
    BoundedSemaphore = BoundedSemaphore
    Barrier = Barrier
    Queue = Queue
    LifoQueue = LifoQueue
    PriorityQueue = PriorityQueue
    TaskGroup = TaskGroup
    StreamReader = StreamReader
    StreamWriter = StreamWriter
    Server = Server
    subprocess = AsyncSubprocess
    CancelledError = mirrors.CancelledError
    TimeoutError = mirrors.TimeoutError
    InvalidStateError = InvalidStateError
    QueueEmpty = QueueEmpty
    QueueFull = QueueFull
    QueueShutDown = QueueShutDown
    BrokenBarrierError = BrokenBarrierError
    IncompleteReadError = IncompleteReadError
    LimitOverrunError = LimitOverrunError
    FIRST_COMPLETED = Str("FIRST_COMPLETED")
    FIRST_EXCEPTION = Str("FIRST_EXCEPTION")
    ALL_COMPLETED = Str("ALL_COMPLETED")

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Async has no instances — send its messages to the class, "
            "as in Async.run(obj.main())"
        )

    @staticmethod
    def run(coroutine: Awaitable[object]) -> object:
        awaitable = _awaitable(coroutine, "run", "a coroutine")
        # Inside a running loop `asyncio.run` refuses, in CPython's words,
        # before it touches its argument, and leaves that argument unawaited.
        if _loop_is_running():
            discard(awaitable)
        return asyncio.run(awaitable)

    @staticmethod
    def sleep(delay: object, result: object = none) -> Coroutine:
        seconds = seconds_of(delay)
        if seconds is MISSING:
            raise mirrors.TypeError(
                f"#sleep expects a number, got {describe_operand(delay)}"
            )
        return Coroutine._of(_sleep(seconds, result))

    @staticmethod
    def gather(
        *coroutines: Awaitable[Object], return_exceptions: Boolean | bool = False
    ) -> Coroutine:
        try:
            awaitables = tuple(
                _awaitable(c, "gather", "coroutines") for c in coroutines
            )
            flag = _flag(return_exceptions, "gather", "return_exceptions")
        except mirrors.TypeError:
            for coroutine in coroutines:
                discard(coroutine)
            raise
        return Coroutine._of(_gather(awaitables, return_exceptions=flag))

    @staticmethod
    def timeout(delay: Int | Float | NoneClass) -> Timeout:
        if delay is none:
            return Timeout._of(None)
        if not isinstance(delay, (Int, Float)):
            raise mirrors.TypeError(
                f"#timeout expects a number or none, got {describe_operand(delay)}"
            )
        return Timeout._of(cast("float", to_python(delay)))

    @staticmethod
    def create_task(
        coro: object = MISSING, *, name: object = none, eager_start: object = none
    ) -> Task:
        return cast("Task", wrap(new_task(coro, "create_task", name, eager_start)))

    @staticmethod
    def current_task() -> Task | NoneClass:
        require_loop("current_task")
        native = asyncio.current_task()
        return none if native is None else cast("Task", wrap(native))

    @staticmethod
    def all_tasks() -> Set:
        require_loop("all_tasks")
        return Set(*map(wrap, asyncio.all_tasks()))

    @staticmethod
    def wait_for(fut: Awaitable[object], timeout: object) -> Coroutine:
        awaitable = _awaitable(fut, "wait_for", "a coroutine")
        try:
            delay = _a_delay(timeout, "wait_for", "timeout")
        except mirrors.TypeError:
            discard(awaitable)
            raise
        return Coroutine._of(answered(asyncio.wait_for(awaitable_of(awaitable), delay)))

    @staticmethod
    def wait(
        fs: object,
        *,
        timeout: object = none,
        return_when: object = ALL_COMPLETED,
    ) -> Coroutine:
        handed = list(a_collection(fs, "wait"))
        try:
            natives = {a_future(f, "wait") for f in handed}
        except mirrors.TypeError:
            for value in handed:
                discard(value)
            raise
        if not natives:
            raise mirrors.ValueError("#wait expects at least one task or future")
        when = str(return_when) if isinstance(return_when, Str) else None
        if when not in _RETURN_WHEN:
            raise mirrors.ValueError(
                "#wait's return_when must be Async.FIRST_COMPLETED, "
                "Async.FIRST_EXCEPTION or Async.ALL_COMPLETED, "
                f"got {describe_operand(return_when)}"
            )
        delay = _a_delay(timeout, "wait", "timeout")
        return Coroutine._of(_wait(natives, delay, when))

    @staticmethod
    def shield(arg: Awaitable[object]) -> Future:
        awaitable = _awaitable(arg, "shield", "a coroutine")
        require_loop("shield", (awaitable,))
        inner = (
            awaitable._raw if isinstance(awaitable, Future) else coroutine_of(awaitable)
        )
        return wrap(asyncio.shield(inner))

    @staticmethod
    def to_thread(
        func: object = MISSING, /, *args: object, **kwargs: object
    ) -> Coroutine:
        """Python's `asyncio.to_thread`: `func` run on a thread, its answer awaited.

        The thread is `Threading`'s kind (ADR 227), and the coroutine answers
        what the block answered, or raises what it raised (ADR 270).
        """
        if func is MISSING or not callable(func):
            got = "nothing" if func is MISSING else describe_operand(func)
            raise mirrors.TypeError(
                f"#to_thread takes a block to run on a thread, got {got} — "
                "write .to_thread(lambda: …)"
            )
        return Coroutine._of(asyncio.to_thread(func, *args, **kwargs))

    @staticmethod
    def open_connection(
        host: object = none,
        port: object = none,
        *,
        limit: object = none,
        ssl: object = none,
    ) -> Coroutine:
        """Python's `asyncio.open_connection`: a reader and a writer (ADR 271)."""
        return open_connection(host, port, limit=limit, ssl=ssl)

    @staticmethod
    def open_unix_connection(path: object = none, *, limit: object = none) -> Coroutine:
        """Python's `asyncio.open_unix_connection`, over a socket file."""
        return open_unix_connection(path, limit=limit)

    @staticmethod
    def start_server(
        client_connected_cb: object = MISSING,
        host: object = none,
        port: object = none,
        *,
        limit: object = none,
        ssl: object = none,
    ) -> Coroutine:
        """Python's `asyncio.start_server`: a `Server` that hands each client's
        reader and writer to `client_connected_cb`."""
        return start_server(client_connected_cb, host, port, limit=limit, ssl=ssl)

    @staticmethod
    def start_unix_server(
        client_connected_cb: object = MISSING,
        path: object = none,
        *,
        limit: object = none,
    ) -> Coroutine:
        """Python's `asyncio.start_unix_server`, listening on a socket file."""
        return start_unix_server(client_connected_cb, path, limit=limit)

    @staticmethod
    def create_subprocess_exec(
        program: object = MISSING,
        *args: object,
        stdin: object = none,
        stdout: object = none,
        stderr: object = none,
        limit: object = none,
        **kwargs: object,
    ) -> Coroutine:
        """Python's `asyncio.create_subprocess_exec`: a `Process` (ADR 272)."""
        if program is MISSING:
            raise mirrors.TypeError(
                "#create_subprocess_exec takes the program to run, got nothing — "
                'write .create_subprocess_exec("ls", "-l")'
            )
        options = {"stdin": stdin, "stdout": stdout, "stderr": stderr, "limit": limit}
        return create_subprocess_exec((program, *args), options | kwargs)

    @staticmethod
    def create_subprocess_shell(
        cmd: object = MISSING,
        *,
        stdin: object = none,
        stdout: object = none,
        stderr: object = none,
        limit: object = none,
        **kwargs: object,
    ) -> Coroutine:
        """Python's `asyncio.create_subprocess_shell`: a `Process` running a shell line."""
        if cmd is MISSING:
            raise mirrors.TypeError(
                "#create_subprocess_shell takes a command line, got nothing — "
                'write .create_subprocess_shell("ls -l")'
            )
        options = {"stdin": stdin, "stdout": stdout, "stderr": stderr, "limit": limit}
        return create_subprocess_shell(cmd, options | kwargs)

    @staticmethod
    def for_each(iterable: object = MISSING, block: object = MISSING) -> Coroutine:
        """Python's `async for`, as a coroutine: `block` on each value.

        `iterable` is anything with `__aiter__`: an `AsyncGenerator`, or a
        program's own class. A coroutine `block` answers is awaited before
        the next value, as an `async for` body's `await` is (ADR 267).
        """
        if iterable is MISSING or block is MISSING:
            raise mirrors.TypeError(
                "#for_each takes an async stream and a block — write "
                ".for_each(stream, lambda value: …)"
            )
        if not hasattr(type(iterable), "__aiter__"):
            raise mirrors.TypeError(
                f"#for_each walks an async stream, got {describe_operand(iterable)}"
                " — send #do to a collection"
            )
        return Coroutine._of(
            walk(
                iterable,
                _require_block(
                    block,
                    "#for_each's block",
                    "write Async.for_each(stream, lambda value: …)",
                ),
            )
        )

    @staticmethod
    def as_completed(fs: object, *, timeout: object = none) -> _AsCompleted:
        handed = list(a_collection(fs, "as_completed"))
        try:
            for value in handed:
                _awaitable(value, "as_completed", "coroutines")
            delay = _a_delay(timeout, "as_completed", "timeout")
        except mirrors.TypeError:
            for value in handed:
                discard(value)
            raise
        require_loop("as_completed", tuple(handed))
        natives = [v._raw if isinstance(v, Future) else coroutine_of(v) for v in handed]
        return _AsCompleted._of(
            cast(
                "Iterable[Coroutine]",
                _answers(asyncio.as_completed(natives, timeout=delay)),
            )
        )
