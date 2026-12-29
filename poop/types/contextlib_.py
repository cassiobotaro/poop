"""`Contextlib`, the injected class that mirrors part of Python's `contextlib`.

Built as `Zipfile` is
(`doc/adr/0158-contextlib-is-an-injected-class-mirroring-part-of-the-contextlib-module.md`):
each manager `contextlib` defines is a POOP type reached through the class
and built by calling it, which `With` enters and exits. `contextmanager` turns
a method or block that yields into one (ADR 265), and `asynccontextmanager`
an async method that yields into one `AsyncWith` enters (ADR 268).
`ContextDecorator` is left out.
"""

import contextlib
import os
from functools import wraps
from inspect import isasyncgen, isawaitable, isgenerator
from typing import TYPE_CHECKING, Any, Never, Self, cast, final, override

from poop.types import mirrors
from poop.types._argument import a_block
from poop.types._filelike import filelike
from poop.types._message import article, describe_operand
from poop.types._pathlike import pathed
from poop.types._unwrap import _is_absent
from poop.types.async_generator import AsyncGenerator
from poop.types.async_with import _slot
from poop.types.block import Block
from poop.types.coroutine import Coroutine, discard
from poop.types.error import Error
from poop.types.exceptions import poop_class_of
from poop.types.file import File
from poop.types.generator import Generator
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.path_ import answer as on_disk
from poop.types.with_ import protocol_of

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator as RawAsyncGenerator
    from collections.abc import Awaitable, Callable
    from collections.abc import Generator as RawGenerator
    from types import TracebackType

    from poop.types.none import NoneClass

    type Native = tuple[
        type[BaseException] | None, BaseException | None, TracebackType | None
    ]


def _native(kind: object, error: object, _trace: object) -> Native:
    """What a native `__exit__` takes, from what `With` or a native stack hands.

    `With` hands the mirror class, an `Error` and `none`; a native
    `ExitStack` that holds a POOP manager hands Python's three values.
    """
    if _is_absent(kind):
        return None, None, None
    exc = error._exception if isinstance(error, Error) else error
    if not isinstance(exc, BaseException):  # pragma: no cover — a kind comes with one
        return None, None, None
    # The mirror class, as `With` hands it, so a manager that matches the
    # kind (`suppress(ZeroDivisionError)`) matches POOP's classes, which are
    # the ones a program names.
    return cast("type[BaseException]", poop_class_of(exc)), exc, exc.__traceback__


def _poop(kind: object, exc: object) -> tuple[object, object, object]:
    """What `With` hands a POOP block, from Python's three values."""
    if not isinstance(exc, BaseException):
        return none, none, none
    del kind
    return poop_class_of(exc), Error(exc), none


def _unwinding(cm: object, exit_: Callable[..., object]) -> Callable[..., bool]:
    """`cm`'s exit as a stack calls it, handed what `With` hands a manager."""

    def unwound(kind: object, exc: object, _trace: object) -> bool:
        return bool(exit_(cm, *_poop(kind, exc)))

    return unwound


def _unwinding_async(
    cm: object, exit_: Callable[..., object]
) -> Callable[..., Awaitable[bool]]:
    async def unwound(kind: object, exc: object, _trace: object) -> bool:
        return bool(await _slot(cm, "exit", exit_(cm, *_poop(kind, exc))))

    return unwound


class AbstractContextManager(Object, name="AbstractContextManager"):
    """A native `contextlib` manager, entered and exited by `With`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: contextlib.AbstractContextManager[Any]

    def _entered(self, value: object) -> object:
        """What the body is handed, from what the native's enter answers."""
        del value
        return none

    def __enter__(self) -> object:
        return self._entered(on_disk(self._native.__enter__))

    def __exit__(self, kind: object, error: object, trace: object) -> bool:
        return bool(self._native.__exit__(*_native(kind, error, trace)))

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


def _exception_class(value: object) -> type[BaseException]:
    if isinstance(value, type) and issubclass(value, BaseException):
        return value
    raise mirrors.TypeError(
        f"#suppress expects exception classes, got {article(type(value).__name__)}"
    )


@final
class suppress(AbstractContextManager, name="suppress"):  # noqa: N801 — contextlib's own name
    """A `With` body whose failure of one of `exceptions` is dropped.

    A group loses the members of those classes, and is raised with the rest.
    """

    __slots__ = ("_kinds",)

    def __init__(self, *exceptions: object) -> None:
        self._kinds = tuple(_exception_class(e) for e in exceptions)
        self._native = contextlib.suppress(*self._kinds)

    @override
    def __exit__(self, kind: object, error: object, trace: object) -> bool:
        _, group, _ = _native(kind, error, trace)
        if not isinstance(group, BaseExceptionGroup) or isinstance(group, self._kinds):
            return super().__exit__(kind, error, trace)
        # Split here: `contextlib` reads what a program's `split` answers.
        _, rest = BaseExceptionGroup.split(
            group, lambda member: isinstance(member, self._kinds)
        )
        if rest is None:
            return True
        raise rest


@final
class closing(AbstractContextManager, name="closing"):  # noqa: N801 — contextlib's own name
    """`thing`, handed to the body, sent `close` when the body ends."""

    __slots__ = ("_thing",)

    def __init__(self, thing: object) -> None:
        self._thing = thing
        self._native = contextlib.closing(thing)  # ty: ignore[invalid-argument-type]

    def _entered(self, value: object) -> object:
        del value
        return self._thing


@final
class nullcontext(AbstractContextManager, name="nullcontext"):  # noqa: N801 — contextlib's own name
    """A manager that does nothing, and hands the body `enter_result`."""

    __slots__ = ("_result",)

    def __init__(self, enter_result: object = None) -> None:
        self._result = none if enter_result is None else enter_result
        self._native = contextlib.nullcontext()

    def _entered(self, value: object) -> object:
        del value
        return self._result

    # Python's is both kinds of manager, so `AsyncWith` enters it too.

    async def __aenter__(self) -> object:
        return self._result

    async def __aexit__(self, *_raised: object) -> NoneClass:
        return none


@final
class chdir(AbstractContextManager, name="chdir"):  # noqa: N801 — contextlib's own name
    """The working directory moved to `path` while the body runs."""

    __slots__ = ()

    def __init__(self, path: object) -> None:
        path = pathed(path)
        if isinstance(path, PurePath):
            native: object = path._native
        else:
            native = getattr(path, "_value", path)
        if not isinstance(native, str | os.PathLike):
            raise mirrors.TypeError(
                "#chdir's path must be a str or a path, "
                f"got {article(type(path).__name__)}"
            )
        self._native = contextlib.chdir(native)


def _text_file(value: object, selector: str) -> Any:  # noqa: ANN401 — a native text file
    if _is_absent(value):
        return None  # a stream that is `None` drops what is printed, as Python's does
    if isinstance(value, File) and not value._binary:
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        f"#{selector}'s new_target must be a file opened as text, "
        f"got {article(type(value).__name__)}"
    )


class RedirectStream(AbstractContextManager, name="AbstractContextManager"):
    __slots__ = ("_target",)

    _target: File

    def _entered(self, value: object) -> object:
        del value
        return self._target


@final
class redirect_stdout(RedirectStream, name="redirect_stdout"):  # noqa: N801 — contextlib's own name
    """What the body prints written to `new_target`, a `File`, instead."""

    __slots__ = ()

    def __init__(self, new_target: object) -> None:
        self._native = contextlib.redirect_stdout(
            _text_file(new_target, "redirect_stdout")
        )
        self._target = new_target  # ty: ignore[invalid-assignment]


@final
class redirect_stderr(RedirectStream, name="redirect_stderr"):  # noqa: N801 — contextlib's own name
    """What the body writes to the error stream written to `new_target`."""

    __slots__ = ()

    def __init__(self, new_target: object) -> None:
        self._native = contextlib.redirect_stderr(
            _text_file(new_target, "redirect_stderr")
        )
        self._target = new_target  # ty: ignore[invalid-assignment]


@final
class ExitStack(Object, name="ExitStack"):
    """Managers and callbacks unwound together, last in first out.

    `With` enters it, and the stack is closed when the body ends; `close`
    unwinds it at once.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: contextlib.ExitStack

    def __init__(self) -> None:
        self._native = contextlib.ExitStack()

    @classmethod
    def _of(cls, native: contextlib.ExitStack) -> ExitStack:
        stack = object.__new__(cls)
        stack._native = native
        return stack

    def enter_context(self, cm: object) -> object:
        # The protocol checked as `With` checks it, so a value that is no
        # manager is refused in POOP's words.
        enter, exit_ = protocol_of(cm)
        value = enter(cm)
        self._native.push(_unwinding(cm, exit_))
        return value

    def push(self, exit: object) -> object:  # noqa: A002 — contextlib's own name
        """A manager's exit, or a block over a failure's kind, error and trace."""
        kind: Any = type(exit)
        if hasattr(kind, "__exit__"):
            self._native.push(_unwinding(exit, kind.__exit__))
            return exit
        block = a_block(
            exit,
            "push",
            "a manager or a block over a failure",
            spelt="lambda kind, error, trace: …",
        )

        def unwound(kind: object, exc: object, _trace: object) -> bool:
            return bool(block(*_poop(kind, exc)))

        self._native.push(unwound)
        return exit

    def callback(self, callback: object, /, *args: object, **kwds: object) -> object:
        block: Callable[..., object] = a_block(
            callback, "callback", "a block", spelt="lambda: …"
        )
        self._native.callback(block, *args, **kwds)
        return callback

    def pop_all(self) -> Self:
        # Python makes one of the class it is sent to, `__init__` and all.
        made = type(self)()
        made._native = self._native.pop_all()
        return made

    def close(self) -> NoneClass:
        self._native.close()
        return none

    def __enter__(self) -> ExitStack:
        return self

    def __exit__(self, kind: object, error: object, trace: object) -> bool:
        return bool(self._native.__exit__(*_native(kind, error, trace)))

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


async def _awaited(answer: object, selector: str) -> object:
    """What a block handed to an async stack answered, once awaited.

    Left to `await`, a block that answers no coroutine would be refused in
    CPython's words, which name the expression and not the message.
    """
    if not isawaitable(answer):
        raise mirrors.TypeError(
            f"#{selector}'s block answered {describe_operand(answer)}, which "
            "cannot be awaited — hand it an async method"
        )
    return await answer


async def _closed(native: contextlib.AsyncExitStack) -> NoneClass:
    await native.aclose()
    return none


@final
class AsyncExitStack(Object, name="AsyncExitStack"):
    """`ExitStack` for asynchronous managers, entered with `AsyncWith`.

    It answers what `ExitStack` answers, and `enter_async_context`,
    `push_async_exit`, `push_async_callback` and `aclose`, which answer a
    coroutine for `await_` (ADR 170).
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: contextlib.AsyncExitStack

    def __init__(self) -> None:
        self._native = contextlib.AsyncExitStack()

    @classmethod
    def _of(cls, native: contextlib.AsyncExitStack) -> AsyncExitStack:
        stack = object.__new__(cls)
        stack._native = native
        return stack

    def enter_context(self, cm: object) -> object:
        enter, exit_ = protocol_of(cm)
        value = enter(cm)
        self._native.push(_unwinding(cm, exit_))
        return value

    def push(self, exit: object) -> object:  # noqa: A002 — contextlib's own name
        kind: Any = type(exit)
        if hasattr(kind, "__exit__"):
            self._native.push(_unwinding(exit, kind.__exit__))
            return exit
        block = a_block(
            exit,
            "push",
            "a manager or a block over a failure",
            spelt="lambda kind, error, trace: …",
        )

        def unwound(kind: object, exc: object, _trace: object) -> bool:
            return bool(block(*_poop(kind, exc)))

        self._native.push(unwound)
        return exit

    def callback(self, callback: object, /, *args: object, **kwds: object) -> object:
        block: Callable[..., object] = a_block(
            callback, "callback", "a block", spelt="lambda: …"
        )
        self._native.callback(block, *args, **kwds)
        return callback

    def enter_async_context(self, cm: object) -> Coroutine:
        enter, exit_ = protocol_of(
            cm, ("__aenter__", "__aexit__"), "asynchronous context manager"
        )

        async def entered() -> object:
            value = await _slot(cm, "enter", enter(cm))
            self._native.push_async_exit(_unwinding_async(cm, exit_))
            return value

        return Coroutine._of(entered())

    def push_async_exit(self, exit: object) -> object:  # noqa: A002 — contextlib's own name
        """An async manager's exit, or an async block over kind, error and trace."""
        kind: Any = type(exit)
        if hasattr(kind, "__aexit__"):
            self._native.push_async_exit(_unwinding_async(exit, kind.__aexit__))
            return exit
        block = a_block(
            exit,
            "push_async_exit",
            "an asynchronous manager or a block over a failure",
            spelt="lambda kind, error, trace: …",
        )

        async def unwound(kind: object, exc: object, _trace: object) -> bool:
            return bool(await _awaited(block(*_poop(kind, exc)), "push_async_exit"))

        self._native.push_async_exit(unwound)
        return exit

    def push_async_callback(
        self, callback: object, /, *args: object, **kwds: object
    ) -> object:
        block: Callable[..., object] = a_block(
            callback, "push_async_callback", "a block", spelt="lambda: …"
        )

        async def unwound() -> object:
            return await _awaited(block(*args, **kwds), "push_async_callback")

        self._native.push_async_callback(unwound)
        return callback

    def pop_all(self) -> Self:
        made = type(self)()
        made._native = self._native.pop_all()
        return made

    def aclose(self) -> Coroutine:
        return Coroutine._of(_closed(self._native))

    async def __aenter__(self) -> AsyncExitStack:
        return self

    async def __aexit__(self, kind: object, error: object, trace: object) -> bool:
        return bool(await self._native.__aexit__(*_native(kind, error, trace)))

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class GeneratorContextManager(AbstractContextManager, name="GeneratorContextManager"):
    """What a function `contextmanager` made answers: its generator as a manager.

    CPython names the class `_GeneratorContextManager`; POOP drops the
    underscore, as it does for `lru_cache_wrapper` (ADR 15).
    """

    __slots__ = ()

    def __init__(self, /, *_args: object, **_kwargs: object) -> None:
        raise mirrors.TypeError(
            "GeneratorContextManager has no constructor — a function "
            "Contextlib.contextmanager made answers one"
        )

    @classmethod
    def _of(cls, answer: object) -> GeneratorContextManager:
        raw: RawGenerator[object]
        if isinstance(answer, Generator):
            raw = cast("RawGenerator[object]", answer._raw())
        elif isgenerator(answer):
            # A method decorated in its class body: the decorator runs before
            # the class wraps its generator functions.
            raw = cast("RawGenerator[object]", answer)
        else:
            raise mirrors.TypeError(
                "#contextmanager's function must yield, "
                f"got {article(type(answer).__name__)}"
            )
        made = object.__new__(cls)

        def body() -> RawGenerator[object]:
            return raw

        made._native = contextlib.contextmanager(body)()
        return made

    def _entered(self, value: object) -> object:
        return value


def _contextmanager(function: object) -> Block[..., GeneratorContextManager]:
    """`function`, which yields once, made to answer a manager `With` enters."""
    body = a_block(function, "contextmanager")

    @wraps(body)
    def manager(*args: object, **kwargs: object) -> GeneratorContextManager:
        return GeneratorContextManager._of(body(*args, **kwargs))

    return Block(manager)


@final
class AsyncGeneratorContextManager(Object, name="AsyncGeneratorContextManager"):
    """What a function `asynccontextmanager` made answers, entered by `AsyncWith`.

    CPython names the class `_AsyncGeneratorContextManager`; POOP drops the
    underscore, as `GeneratorContextManager` does (ADR 268).
    """

    __slots__ = ("_native",)

    _native: contextlib.AbstractAsyncContextManager[Any]

    def __init__(self, /, *_args: object, **_kwargs: object) -> None:
        raise mirrors.TypeError(
            "AsyncGeneratorContextManager has no constructor — a function "
            "Contextlib.asynccontextmanager made answers one"
        )

    @classmethod
    def _of(cls, answer: object) -> AsyncGeneratorContextManager:
        raw: RawAsyncGenerator[object]
        if isinstance(answer, AsyncGenerator):
            raw = cast("RawAsyncGenerator[object]", answer._raw)
        elif isasyncgen(answer):
            # A method decorated in its class body, as for `contextmanager`.
            raw = cast("RawAsyncGenerator[object]", answer)
        else:
            discard(answer)
            raise mirrors.TypeError(
                "#asynccontextmanager's function must be an async method that "
                f"yields, got {describe_operand(answer)}"
            )
        made = object.__new__(cls)

        def body() -> RawAsyncGenerator[object]:
            return raw

        made._native = contextlib.asynccontextmanager(body)()
        return made

    async def __aenter__(self) -> object:
        return await self._native.__aenter__()

    async def __aexit__(self, kind: object, error: object, trace: object) -> bool:
        return bool(await self._native.__aexit__(*_native(kind, error, trace)))

    def __str__(self) -> str:
        return "<AsyncGeneratorContextManager>"


def _asynccontextmanager(
    function: object,
) -> Block[..., AsyncGeneratorContextManager]:
    """`function`, an async method that yields once, made into an async manager."""
    body = a_block(function, "asynccontextmanager")

    @wraps(body)
    def manager(*args: object, **kwargs: object) -> AsyncGeneratorContextManager:
        return AsyncGeneratorContextManager._of(body(*args, **kwargs))

    return Block(manager)


@final
class aclosing(Object, name="aclosing"):  # noqa: N801 — contextlib's own name
    """`thing`, handed to an `AsyncWith` body, sent `aclose` and awaited after it."""

    __slots__ = (
        "__weakref__",
        "_thing",
    )

    def __init__(self, thing: object) -> None:
        if not hasattr(thing, "aclose"):
            raise mirrors.TypeError(
                "#aclosing expects something that understands #aclose, such as "
                f"an async generator, got {describe_operand(thing)}"
            )
        self._thing = thing

    async def __aenter__(self) -> object:
        return self._thing

    async def __aexit__(self, kind: object, error: object, trace: object) -> bool:
        del kind, error, trace
        answer = cast("Any", self._thing).aclose()
        if not isawaitable(answer):
            raise mirrors.TypeError(
                f"#aclosing's #aclose answered {describe_operand(answer)}, which "
                "cannot be awaited — hand it an async generator"
            )
        await answer
        return False

    def __str__(self) -> str:
        return "<aclosing>"


@final
class Contextlib(Object, name="Contextlib"):
    """Python's `contextlib`, as a class: `Contextlib.suppress(KeyError)`.

    The managers in Python 3.15's `contextlib.__all__`, which `With` enters.
    `tests/test_types/test_contextlib.py` holds the class to it, less the
    names ADR 158 leaves out, so a name a later Python adds fails the suite
    instead of going unmirrored.
    """

    __slots__ = ()

    suppress = suppress
    closing = closing
    nullcontext = nullcontext
    chdir = chdir
    redirect_stdout = redirect_stdout
    redirect_stderr = redirect_stderr
    ExitStack = ExitStack
    AsyncExitStack = AsyncExitStack
    aclosing = aclosing

    @staticmethod
    def contextmanager(func: object) -> Block[..., GeneratorContextManager]:
        return _contextmanager(func)

    @staticmethod
    def asynccontextmanager(
        func: object,
    ) -> Block[..., AsyncGeneratorContextManager]:
        return _asynccontextmanager(func)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Contextlib has no instances — send its functions to the class, "
            "as in Contextlib.suppress(KeyError)"
        )
