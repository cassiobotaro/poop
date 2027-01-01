from inspect import isawaitable
from typing import TYPE_CHECKING, cast

from poop.types import mirrors
from poop.types._argument import a_class
from poop.types._message import describe_operand
from poop.types._sentinel import MISSING
from poop.types.block import _require_block
from poop.types.coroutine import refuse_awaitable
from poop.types.error import Error
from poop.types.exceptions import group_parts
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Generator


def _exception_class(member: object) -> type[BaseException]:
    """`member` when it is an exception class, else the refusal `except_` gives."""
    if isinstance(member, type) and issubclass(member, BaseException):
        return member
    raise mirrors.TypeError(
        f"#except_ catches exception classes, and "
        f"{getattr(member, '__name__', member)!s} is not one"
    )


def _exception_kind(
    kind: object,
) -> type[BaseException] | tuple[type[BaseException], ...]:
    """The kind `except_` will match on, checked where it was written.

    Checked when `except_` is sent, not left to `isinstance` inside
    `_execute`: there a quoted class name would answer `isinstance() arg 2
    must be a type, a tuple of types, or a union`, the banned builtin spelt as
    the call replacing it, and only when the protected block *raised*. The
    same mistake would report or say nothing depending on something else
    entirely, and saying nothing means the handler is never installed.

    A POOP `Tuple` unwraps to the native one `isinstance` needs, so Python's
    own "catch either" spelling works; and a
    class that is no exception is refused, as CPython refuses `except int`,
    because a handler that can never fire is a mistake worth naming.
    """
    resolved = a_class(
        tuple(kind._items) if isinstance(kind, Tuple) else kind, "except_"
    )
    if isinstance(resolved, tuple):
        return tuple(_exception_class(member) for member in resolved)
    return _exception_class(resolved)


type _Handlers = list[
    tuple[
        type[BaseException] | tuple[type[BaseException], ...],
        Callable[[Error], object],
    ]
]


def _star_parts(
    raised: BaseException, handlers: _Handlers
) -> tuple[list[tuple[Callable[[Error], object], BaseException]], BaseException | None]:
    """Each `except_star` handler's part of `raised`, and what none of them took.

    Split before any handler runs, as CPython splits before it runs a clause's
    body: a handler's own failure does not change what the next one is handed.
    A lone exception is put in a group of one first, as `except*` does.
    """
    rest: BaseException | None = (
        raised
        if isinstance(raised, BaseExceptionGroup)
        else mirrors.BaseExceptionGroup(Str(""), [raised])
    )
    parts: list[tuple[Callable[[Error], object], BaseException]] = []
    for kind, handler in handlers:
        if rest is None:
            break
        # The native's own, not the mirror's, which answers POOP values.
        # A predicate, as the mirror's `split` uses: `isinstance` asks the
        # mirror, where CPython's subtype test would miss a native member.
        part, rest = group_parts(
            cast("BaseExceptionGroup", rest),
            lambda member, kind=kind: isinstance(member, kind),
        )
        if part is not None:
            parts.append((handler, part))
    return parts, rest


def _raise_what_is_left(
    original: BaseException,
    parts: list[tuple[Callable[[Error], object], BaseException]],
    rest: BaseException | None,
    raised: list[BaseException],
) -> None:
    """Raise again what `except*` would: the rest, and what the handlers raised.

    Nothing matched: the exception itself, untouched, a lone one included.
    Something left and nothing raised: the rest, a group. A handler raised:
    one group of what they raised and the rest.
    """
    if not parts:
        raise original
    if raised:
        raise mirrors.BaseExceptionGroup(
            Str(""), [*raised, *([] if rest is None else [rest])]
        )
    if rest is not None:
        raise rest


def _run_star(raised: BaseException, handlers: _Handlers) -> object:
    """Run each `except_star` handler on its part; answer the last one's value."""
    parts, rest = _star_parts(raised, handlers)
    failures: list[BaseException] = []
    result: object = none
    for handler, part in parts:
        try:
            result = handler(Error(part))
        except BaseException as failure:  # noqa: BLE001 — gathered, as except* gathers them
            failures.append(failure)
    _raise_what_is_left(raised, parts, rest, failures)
    return result


async def _run_plain_async(raised: BaseException, handlers: _Handlers) -> object:
    """The first matching `except_` handler's value, awaited, or `MISSING`.

    `MISSING` rather than a raise, so the caller re-raises with a bare
    `raise`, which leaves the traceback as it was.
    """
    for exc_type, handler in handlers:
        if isinstance(raised, exc_type):
            return await _settled(handler(Error(raised)))
    return MISSING


async def _run_star_async(raised: BaseException, handlers: _Handlers) -> object:
    """`_run_star` for an awaited `Try`, a handler's coroutine awaited."""
    parts, rest = _star_parts(raised, handlers)
    failures: list[BaseException] = []
    result: object = none
    for handler, part in parts:
        try:
            result = await _settled(handler(Error(part)))
        except BaseException as failure:  # noqa: BLE001 — gathered, as except* gathers them
            failures.append(failure)
    _raise_what_is_left(raised, parts, rest, failures)
    return result


class Try(Object, name="Try"):
    """Smalltalk-style try/except/finally as a message-passing builder.

    Execution is deferred: the block runs only when .run() or .finally_() is called.
    Unhandled exceptions are always re-raised.

    `.run()` and `.finally_()` answer the protected block's value, or the
    matching handler's when one fires — like every other POOP block, and like
    Smalltalk's `on:do:`. Both are terminal; `.except_()` and `.else_()` are
    what chain.

    Usage:
        Try(lambda: risky()).except_(ValueError, lambda e: e.message().print()).run()
        Try(lambda: risky()).except_(ValueError, handler).finally_(lambda: cleanup())
        value = Try(lambda: int(text)).except_(ValueError, lambda e: -1).run()
        doubled = Try(lambda: int(text)).else_(lambda n: n * 2).run()
    """

    __slots__ = (
        "_block",
        "_else_block",
        "_executed",
        "_finally_block",
        "_handlers",
        "_star",
    )

    def __init__(
        self, block: Callable[[], object] | MISSING = MISSING, /, *extra: object
    ) -> None:
        # Counted here, in POOP's words, as every builtin constructor counts
        # through its converter: `Try` is bound as a class, so a wrong count
        # left to CPython's call machinery would answer `Try.__init__()
        # missing 1 required positional argument`, a dunder and a phrase POOP
        # bans, from the one construct a program is invited to spell.
        if block is MISSING or extra:
            given = "nothing" if block is MISSING else f"{len(extra) + 1} arguments"
            raise mirrors.TypeError(
                f"Try takes one block, got {given} — write Try(lambda: …)"
            )
        self._block = _require_block(
            block, "the protected argument", "write Try(lambda: …)"
        )
        self._handlers: list[
            tuple[
                type[BaseException] | tuple[type[BaseException], ...],
                Callable[[Error], object],
            ]
        ] = []
        self._else_block: Callable[[object], object] | None = None
        self._finally_block: Callable[[], object] | None = None
        self._executed = False
        # Whether the handlers are `except_star`'s, which a Try cannot mix
        # with `except_`'s, as a Python `try` cannot; `None` before either.
        self._star: bool | None = None

    def except_(
        self,
        exc_type: type[BaseException],
        handler: Callable[[Error], object],
    ) -> Try:
        # Both arguments checked here, where each has a name, not first looked
        # at inside `_execute`. See `_exception_kind`.
        kind = _exception_kind(exc_type)
        _require_block(
            handler, "the handler", "write .except_(ValueError, lambda e: …)"
        )
        # Once executed the single-use drop has already run; re-populating
        # _handlers would pin the handler closure (and whatever it captured)
        # on a Try that can never consume it again.
        self._clauses_are(star=False)
        if not self._executed:
            self._handlers.append((kind, handler))
        return self

    def except_star(
        self,
        exc_type: type[BaseException],
        handler: Callable[[Error], object],
    ) -> Try:
        """Python's `except*`: the handler gets the part of a group of `exc_type`.

        The block's group is split clause by clause, each handler handed its
        part as an `ExceptionGroup`, and what no clause took is raised again
        as a group; a lone exception that matches is handed over in a group
        of one, as Python does. Several handlers can fire, so the Try answers
        the last one's value (ADR 266).
        """
        kind = _exception_kind(exc_type)
        for member in kind if isinstance(kind, tuple) else (kind,):
            if issubclass(member, BaseExceptionGroup):
                raise mirrors.TypeError(
                    f"#except_star catches the members of a group, and "
                    f"{member.__name__} is a group — send #except_ to catch "
                    f"the group whole"
                )
        _require_block(
            handler, "the handler", "write .except_star(ValueError, lambda group: …)"
        )
        self._clauses_are(star=True)
        if not self._executed:
            self._handlers.append((kind, handler))
        return self

    def _clauses_are(self, *, star: bool) -> None:
        if self._star is not None and self._star is not star:
            raise mirrors.TypeError(
                "a Try cannot mix #except_ and #except_star, as a try cannot "
                "mix except and except*"
            )
        self._star = star

    def else_(self, block: Callable[[object], object] | MISSING = MISSING) -> Try:
        """Python's `else` clause: run `block` only when nothing was raised.

        It receives the protected block's value and answers in its place,
        because a lambda cannot assign: in Python the `try` stores a name and
        the `else` reads it, and here the value is the only thing to hand on.
        Like Python's, it sits outside the handlers and before the cleanup.
        """
        hint = "write .else_(lambda value: …)"
        # `nothing` rather than CPython's `missing 1 required positional
        # argument`, which `_require_block` alone cannot say: it words the
        # argument's type, and an absent one has none.
        if block is MISSING:
            raise mirrors.TypeError(
                f"the else clause must be a block, got nothing — {hint}"
            )
        _require_block(block, "the else clause", hint)
        # One `else`, as Python allows: replacing the first would drop a block
        # in silence, which is what `_require_block` exists to prevent.
        if self._else_block is not None:
            raise mirrors.TypeError("Try already has an else clause — send #else_ once")
        if not self._executed:
            self._else_block = block
        return self

    def finally_(self, block: Callable[[], object] | None = None) -> object:
        # Through `_require_block`, as `.except_`'s handler is: left to the
        # deferred call, `.finally_(5)` would answer `'int' object is not
        # callable` instead of naming the cleanup.
        if block is not None:
            _require_block(block, "the cleanup", "write .finally_(lambda: …)")
        # Store the cleanup closure only while the Try can still run it; a
        # post-execution call is rejected by _execute() below, so retaining
        # `block` here would leak it on the already-dead Try.
        if not self._executed:
            self._finally_block = block
        return self._execute(
            "an awaited Try has no cleanup clause; use AsyncWith for one"
        )

    def run(self) -> object:
        return self._execute("send #await_ to the Try instead of #run")

    def _execute(self, if_awaitable: str) -> object:
        """Run the guard; `if_awaitable` is the remedy named if the block
        answers a coroutine, which would raise only after the guard is over.
        """
        if self._executed:
            raise mirrors.RuntimeError(
                "Try has already been executed; create a new Try instance to retry."
            )
        self._executed = True
        result: object = none
        try:
            result = self._block()
        except BaseException as e:
            if self._star:
                result = _run_star(e, self._handlers)
            else:
                for exc_type, handler in self._handlers:
                    if isinstance(e, exc_type):
                        result = handler(Error(e))
                        break
                else:
                    raise
        else:
            # Outside the handlers, so a refusal is not caught by a handler
            # for `TypeError`.
            refuse_awaitable(
                result,
                "the Try block",
                "the Try block answered a coroutine, which raises only when "
                f"awaited — {if_awaitable}",
            )
            # Python's own `else` clause: outside the handlers above, before
            # the cleanup below, which is exactly the ordering `else_` needs.
            if self._else_block is not None:
                result = self._else_block(result)
        finally:
            # The cleanup block's own value is discarded, mirroring
            # Smalltalk's `ensure:` — it answers the protected block's value.
            if self._finally_block is not None:
                self._finally_block()
            # Single-use: drop the block/handler closures so the executed
            # Try does not pin whatever they captured (re-running raises).
            # `del` for the block, as the lazy views release theirs: the slot
            # keeps its type instead of admitting a `None` the guard above
            # makes unreachable.
            del self._block
            self._handlers = []
            self._else_block = None
            self._finally_block = None
        return result

    def __await__(self) -> Generator[object, None, object]:
        return self._execute_async().__await__()

    async def _execute_async(self) -> object:
        """`_execute` for an awaited `Try`: the block's coroutine is awaited
        inside the guard, and a handler's or `else_`'s is awaited too.

        The control flow is `_execute`'s, written a second time rather than
        threaded through it: a synchronous `_execute` that could answer a
        coroutine would change what `run()` answers
        (`doc/adr/0080-asyncwith-and-an-awaited-try-run-at-the-await-the-synchronous-forms-refuse-a-coroutine.md`).
        """
        if self._executed:
            raise mirrors.RuntimeError(
                "Try has already been executed; create a new Try instance to retry."
            )
        self._executed = True
        result: object = none
        refused = False
        try:
            result = self._block()
            if isawaitable(result):
                result = await cast("Awaitable[object]", result)
            else:
                refused = True
        except BaseException as e:
            run = _run_star_async if self._star else _run_plain_async
            result = await run(e, self._handlers)
            if result is MISSING:
                raise
        else:
            # Outside the handlers, as in `_execute`.
            if refused:
                raise mirrors.TypeError(
                    "the Try block must answer a coroutine, got "
                    f"{describe_operand(result)} — use #run for a block that "
                    "does not await"
                )
            if self._else_block is not None:
                result = await _settled(self._else_block(result))
        finally:
            del self._block
            self._handlers = []
            self._else_block = None
        return result

    def __str__(self) -> str:
        return "Try"


async def _settled(answer: object) -> object:
    """`answer`, awaited first when it can be: a handler or `else_` of an
    awaited `Try` may answer a value or a coroutine."""
    if isawaitable(answer):
        return await answer
    return answer
