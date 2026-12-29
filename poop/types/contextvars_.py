"""`Contextvars`, the injected class that mirrors Python's `contextvars` module.

Built as `Copy` is
(`doc/adr/0188-contextvars-is-an-injected-class-mirroring-the-contextvars-module.md`):
`ContextVar`, `Token` and `Context` are POOP types reached through the class,
and `copy_context` is its message. Each wraps the native object, so a task
`Async` starts runs in a copy of the context it was started from, as Python's
does. A `Context` is read with `Dict`'s spelling and holds only the program's
own variables: the ones the interpreter and the modules behind POOP's types
set are left out.
"""

import contextvars
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_block
from poop.types._iterable_mixin import _IterableMixin
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._unequal import unequal
from poop.types.boolean import Boolean, to_boolean
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.sentinel import Sentinel
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Iterator

    from poop.types.list_iterator import ListIterator


# Every variable a program has built, by the native one it wraps: a native
# `Context` answers its keys as native variables, and a program reads them
# back as the ones it built. Never emptied, as Python's own advice is to build
# a variable once, at the top of a program, and a `Context` keeps a strong
# reference to each of its variables anyway.
_WRAPPED: dict[contextvars.ContextVar[Any], ContextVar] = {}

# `Token.MISSING`, the `old_value` of a token whose variable had no value.
_MISSING = Sentinel(Str("MISSING"), Str("<Token.MISSING>"))


def _a_var(value: object, selector: str) -> ContextVar:
    if isinstance(value, ContextVar):
        return value
    raise mirrors.TypeError(
        f"#{selector} expects a ContextVar, got {article(type(value).__name__)}"
    )


def _a_token(value: object, selector: str) -> Token:
    if isinstance(value, Token):
        return value
    raise mirrors.TypeError(
        f"#{selector} expects a Token, got {article(type(value).__name__)}"
    )


def _reset(var: ContextVar, token: Token) -> None:
    """`var` reset by `token`, with CPython's refusals worded as POOP's.

    CPython names the token and the variable by their `repr`, which carries an
    address (`<Token used var=<ContextVar name='x' at 0x…> at 0x…> has already
    been used once`); the sentences keep what it says without the addresses.
    """
    try:
        var._native.reset(token._native)
    except RuntimeError as caught:
        reraise_programs_own(caught)
        raise mirrors.RuntimeError(
            f"#reset was already sent this token of {var}"
        ) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        if "different ContextVar" in str(exc):
            raise mirrors.ValueError(
                f"#reset expects a token of {var}, got one of {token._var}"
            ) from None
        raise mirrors.ValueError(
            f"#reset expects a token set in this context, got one of {var} "
            "set in another"
        ) from None


@final
class ContextVar(Object, name="ContextVar"):
    """A variable whose value belongs to a context: `Contextvars.ContextVar("user")`.

    `set` answers a `Token`, which `reset` takes back and `With` enters.
    """

    __slots__ = ("_native",)

    _native: contextvars.ContextVar[Any]

    def __init__(self, name: object = MISSING, *, default: object = MISSING) -> None:
        if name is MISSING:
            raise mirrors.TypeError(
                '#ContextVar expects a name, as in Contextvars.ContextVar("user")'
            )
        raw = _faithful(name)
        if not isinstance(raw, str):
            raise mirrors.TypeError(
                f"#ContextVar's name must be a str, got {article(type(name).__name__)}"
            )
        if default is MISSING:
            self._native = contextvars.ContextVar(raw)
        else:
            self._native = contextvars.ContextVar(raw, default=default)
        _WRAPPED[self._native] = self

    @property
    def name(self) -> Str:
        return Str(self._native.name)

    def get(self, default: object = MISSING) -> object:
        if default is not MISSING:
            return self._native.get(default)
        try:
            return self._native.get()
        except LookupError as exc:
            reraise_programs_own(exc)
            raise mirrors.LookupError(
                f"{self} has no value in this context and no default"
            ) from None

    def set(self, value: object) -> Token:
        return Token._of(self._native.set(value), self)

    def reset(self, token: object) -> object:
        _reset(self, _a_token(token, "reset"))
        return none

    def __str__(self) -> str:
        return f"<ContextVar name={self._native.name!r}>"


@final
class Token(Object, name="Token"):
    """What `ContextVar.set` answers: the value it replaced, to `reset` it.

    A context manager for `With`, which resets the variable when the body ends.
    """

    __slots__ = ("_native", "_var")

    _native: contextvars.Token[Any]
    _var: ContextVar

    MISSING = _MISSING

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Token has no constructor — a ContextVar answers one to set, "
            'as in user.set("ana")'
        )

    @classmethod
    def _of(cls, native: contextvars.Token[Any], var: ContextVar) -> Token:
        token = object.__new__(cls)
        token._native = native
        token._var = var
        return token

    @property
    def var(self) -> ContextVar:
        return self._var

    @property
    def old_value(self) -> object:
        value = self._native.old_value
        return _MISSING if value is contextvars.Token.MISSING else value

    def __enter__(self) -> Token:
        return self

    def __exit__(self, *_exc: object) -> None:
        _reset(self._var, self)

    def __str__(self) -> str:
        return f"<Token var={self._var}>"


@final
class Context(_IterableMixin[ContextVar], Object, name="Context"):
    """A mapping from each variable to its value: `Contextvars.copy_context()`.

    Read with `Dict`'s spelling, and never written: `run` sends a block in it,
    and what the block sets stays in the context.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: contextvars.Context

    def __init__(self) -> None:
        self._native = contextvars.Context()

    @classmethod
    def _of(cls, native: contextvars.Context) -> Context:
        context = object.__new__(cls)
        context._native = native
        return context

    def __iter__(self) -> Iterator[ContextVar]:
        # Python walks a context's variables, as a `dict`'s keys.
        return iter(self._vars())

    def __len__(self) -> int:
        return len(self._vars())

    def _vars(self) -> list[ContextVar]:
        return [_WRAPPED[var] for var in self._native if var in _WRAPPED]

    def run(
        self, block: object = MISSING, /, *args: object, **kwargs: object
    ) -> object:
        callable_ = a_block(block, "run", param="")
        try:
            return self._native.run(callable_, *args, **kwargs)
        except RuntimeError as exc:
            reraise_programs_own(exc)
            if "is already entered" not in str(exc):
                raise
            raise mirrors.RuntimeError(
                "#run cannot enter a Context a block already runs in"
            ) from None

    def copy(self) -> Context:
        return Context._of(self._native.copy())

    # Two are equal when each variable has the same value in both.
    __hash__ = None

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, Context):
            return unequal(other)
        return to_boolean(self._native == other._native)

    def at(self, var: object) -> object:
        native = _a_var(var, "at")._native
        if native not in self._native:
            raise mirrors.KeyError(f"Context has no key {var}")
        return self._native[native]

    def get(self, var: object, default: object = None) -> object:
        native = _a_var(var, "get")._native
        if native in self._native:
            return self._native[native]
        return none if default is None else default

    def includes(self, var: object) -> Boolean:
        return to_boolean(_a_var(var, "includes")._native in self._native)

    def keys(self) -> List:
        return List(*self._vars())

    def values(self) -> List:
        return List(*(self._native[var._native] for var in self._vars()))

    def items(self) -> List:
        return List(*(Tuple(var, self._native[var._native]) for var in self._vars()))

    def len(self) -> Int:
        return Int(len(self._vars()))

    def iter(self) -> ListIterator:
        return self.keys().iter()

    def __str__(self) -> str:
        return "<Context>"


@final
class Contextvars(Object, name="Contextvars"):
    """Python's `contextvars`, as a class: `Contextvars.ContextVar("user")`.

    Every name in Python 3.15's `contextvars.__all__`.
    `tests/test_types/test_contextvars.py` holds the class to it, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    ContextVar = ContextVar
    Token = Token
    Context = Context

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Contextvars has no instances — send its functions to the class, "
            'as in Contextvars.ContextVar("user")'
        )

    @staticmethod
    def copy_context() -> Context:
        return Context._of(contextvars.copy_context())
