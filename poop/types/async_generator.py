"""`AsyncGenerator`, what an async method with `yield` in it answers (ADR 267)."""

from functools import wraps
from inspect import isawaitable
from typing import TYPE_CHECKING, Any, Never, Self, cast, final

from poop.types import mirrors
from poop.types._sentinel import MISSING
from poop.types.block import _require_block
from poop.types.coroutine import Coroutine
from poop.types.none import none
from poop.types.object import Object
lazy from poop.types.error import held_by

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator as _Raw
    from collections.abc import AsyncIterator, Awaitable, Callable

    from poop.types.none import NoneClass


def _exhausted() -> Exception:
    return mirrors.StopAsyncIteration(
        "async_generator is exhausted — send #anext with a default"
    )


async def _pulled(step: Awaitable[object], default: object) -> object:
    """What one step of an async generator answers, or `default` past its end."""
    try:
        return await step
    except StopAsyncIteration:
        if default is MISSING:
            raise _exhausted() from None
        return default


async def walk(iterable: object, block: Callable[[object], object]) -> NoneClass:
    """Python's `async for`: `block` on each value, a coroutine it answers awaited."""
    async for value in cast("AsyncIterator[object]", iterable):
        answer = block(value)
        if isawaitable(answer):
            await answer
    return none


@final
class AsyncGenerator(Object, name="async_generator"):
    """CPython's async generator, answering its messages as coroutines.

    `anext`, `asend`, `athrow` and `aclose` are Python's, each answering a
    `Coroutine` to await; `do` is `async for`. The async iteration protocol
    is kept, so `asyncio` and a program's own `__aiter__` walk it too.
    """

    __slots__ = (
        "__weakref__",
        "_raw",
    )

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError("cannot create 'async_generator' instances")

    @classmethod
    def _of(cls, raw: _Raw[object, Any]) -> Self:
        generator = object.__new__(cls)
        generator._raw = raw
        return generator

    def __aiter__(self) -> Self:
        return self

    def __anext__(self) -> Awaitable[object]:
        return self._raw.__anext__()

    def anext(self, default: object = MISSING) -> Coroutine:
        """The next value, awaited; `default` past the end, as `anext(g, d)` answers."""
        return Coroutine._of(_pulled(self._raw.__anext__(), default))

    def asend(self, value: object) -> Coroutine:
        """Resume with `value`, which the `yield` answers; the next value, awaited."""
        return Coroutine._of(
            _pulled(self._raw.asend(None if value is none else value), MISSING)
        )

    def athrow(self, error: BaseException) -> Coroutine:
        """Raise `error` at the `yield`; the next value, awaited."""
        raised = cast("BaseException", held_by(error))
        return Coroutine._of(_pulled(self._raw.athrow(raised), MISSING))

    def aclose(self) -> Coroutine:
        """Finish the generator, running what follows its `yield`; `none`, awaited."""
        return Coroutine._of(self._closed())

    async def _closed(self) -> NoneClass:
        await self._raw.aclose()
        return none

    def do(self, block: Callable[[object], object] | MISSING = MISSING) -> Coroutine:
        """`async for value in g: block(value)`, as a coroutine answering `none`."""
        if block is MISSING:
            raise mirrors.TypeError(
                "#do takes a block, got nothing — write .do(lambda value: …)"
            )
        _require_block(block, "#do's argument", "write .do(lambda value: …)")
        return Coroutine._of(walk(self, block))


def async_generating(function: Callable[..., Any]) -> Callable[..., object]:
    """`function`, an async method whose body yields, made to answer an `AsyncGenerator`."""

    @wraps(function)
    def send(*args: object, **kwargs: object) -> AsyncGenerator:
        return AsyncGenerator._of(function(*args, **kwargs))

    return send
