"""`Warnings`, the injected class that mirrors Python's `warnings` module.

Built as `Contextlib` is
(`doc/adr/0191-warnings-is-an-injected-class-mirroring-the-warnings-module.md`):
`warn`, `filterwarnings`, `simplefilter` and `resetwarnings` are messages of
the class, under `warnings`'s names and with its parameters, and
`catch_warnings` is a manager `With` enters. `deprecated` answers a block
a program sends the block or method to mark, as `Functools.lru_cache` does. The filters are CPython's own,
so a warning a mirrored module raises is filtered with the program's.

The categories are the `Warning` mirrors in `exceptions.py`, names a program
writes as it writes `ValueError`.
"""

import sys
import warnings
from pathlib import Path
from typing import TYPE_CHECKING, Any, Never, TextIO, cast, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._message import article
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.block import Block
from poop.types.exceptions import PoopExcMeta, poop_class_of
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    from types import FrameType, TracebackType

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass

# Every frame under this folder is POOP getting a message to the program:
# a warning names the program's line, never the one in POOP that sent it.
_POOP = str(Path(__file__).resolve().parent.parent)

# The frame that runs a program: a stack walked past it has left the program,
# as a Python script's has left it past its module's frame.
_EXECUTOR = str(Path(_POOP) / "executor.py")

# What a POOP program is to a filter's `module`: the program Python runs is
# `__main__`, which is also what makes a program's own `DeprecationWarning`
# shown by default, as it is in a Python script.
_MODULE = "__main__"


def _text(value: object, selector: str, role: str, default: str) -> str:
    if _is_absent(value):
        return default
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str, got {article(type(value).__name__)}"
    )


def _category(value: object, selector: str) -> type[Warning]:
    """The class a program named, if it is a `Warning` class.

    A mirror stays a mirror, so a warning a filter turns into an error is the
    POOP class a handler names.
    """
    if isinstance(value, type) and issubclass(value, Warning):
        return value
    got = (
        f"the class {value.__name__}"
        if isinstance(value, type)
        else article(type(value).__name__)
    )
    raise mirrors.TypeError(
        f"#{selector}'s category must be a Warning class, got {got}"
    )


def _filtered(value: object, selector: str) -> type[Warning]:
    """The class a filter matches: the native behind a mirror.

    A filter matches by `issubclass`, and Python's own `DeprecationWarning`
    is not a subclass of its mirror, so a filter on the mirror would miss
    every warning a mirrored module raises.
    """
    if _is_absent(value):
        return Warning
    category = _category(value, selector)
    # A program's own subclass carries no `_native` of its own, and stays.
    return cast("type[Warning]", category.__dict__.get("_native", category))


def _action(value: object, selector: str) -> str:
    action = _text(value, selector, "action", "")
    if action not in {"default", "error", "ignore", "always", "all", "module", "once"}:
        raise mirrors.ValueError(f"invalid action: {action!r}")
    return action


def _lineno(value: object, selector: str) -> int:
    lineno = an_int(value, selector, "lineno", 0)
    if lineno < 0:
        raise mirrors.ValueError(
            f"#{selector}'s lineno must be 0 or more, got {lineno}"
        )
    return lineno


def _frame(stacklevel: int) -> FrameType | None:
    """The program's frame `stacklevel` calls up, past POOP's own frames."""
    frame: FrameType | None = sys._getframe(1)
    level = 0
    while frame is not None and frame.f_code.co_filename != _EXECUTOR:
        if not frame.f_code.co_filename.startswith(_POOP):
            level += 1
            if level >= stacklevel:
                return frame
        frame = frame.f_back
    return None


@final
class WarningMessage(Object, name="WarningMessage"):
    """A warning `catch_warnings(record=True)` kept, with where it was raised."""

    __slots__ = (
        "__weakref__",
        "_category",
        "_filename",
        "_line",
        "_lineno",
        "_message",
    )

    def __init__(
        self,
        message: Warning,
        category: type[Warning],
        filename: str,
        lineno: int,
        line: str | None,
    ) -> None:
        self._message = message
        self._category = category
        self._filename = filename
        self._lineno = lineno
        self._line = line

    @property
    def message(self) -> Warning:
        return self._message

    @property
    def category(self) -> PoopExcMeta:
        return poop_class_of(self._message)

    @property
    def filename(self) -> Str:
        return Str(self._filename)

    @property
    def lineno(self) -> Int:
        return Int(self._lineno)

    @property
    def line(self) -> Str | NoneClass:
        return none if self._line is None else Str(self._line)

    def __str__(self) -> str:
        return (
            f"{self._filename}:{self._lineno}: "
            f"{poop_class_of(self._message).__name__}: {self._message}"
        )


@final
class catch_warnings(Object, name="catch_warnings"):  # noqa: N801 — warnings's own name
    """The filters as they were, back when the `With` body ends.

    With `record=True` the body is handed a `List` that each warning raised
    inside is appended to, as a `WarningMessage`, instead of being shown.
    """

    __slots__ = ("__weakref__", "_native", "_record")

    def __init__(
        self,
        *,
        record: Boolean | bool = False,
        action: Str | str | NoneClass | None = None,
        category: object = None,
        lineno: Int | int = 0,
        append: Boolean | bool = False,
    ) -> None:
        self._record = _unwrap_bool(record, False)
        chosen = None if _is_absent(action) else _action(action, "catch_warnings")
        self._native = warnings.catch_warnings(
            action=chosen,  # ty: ignore[invalid-argument-type]
            category=_filtered(category, "catch_warnings"),
            lineno=_lineno(lineno, "catch_warnings"),
            append=_unwrap_bool(append, False),
        )

    def __enter__(self) -> List | NoneClass:
        self._native.__enter__()
        if not self._record:
            return none
        log = List()

        # `showwarning` is the hook Python calls with each warning a filter
        # lets through, and the one `catch_warnings` puts back on exit.
        def keep(  # noqa: PLR0913, PLR0917 — showwarning's own parameters
            message: Warning | str,
            category: type[Warning],
            filename: str,
            lineno: int,
            file: TextIO | None = None,
            line: str | None = None,
        ) -> None:
            del file
            shown = message if isinstance(message, Warning) else category(message)
            log.append(WarningMessage(shown, category, filename, lineno, line))

        # A module function to the checker, and a hook Python reads each time.
        warnings.showwarning = keep  # ty: ignore[invalid-assignment]
        return log

    def __exit__(
        self,
        kind: object,
        error: object,
        trace: TracebackType | object,
    ) -> bool:
        del kind, error, trace
        self._native.__exit__(None, None, None)
        return False

    def __str__(self) -> str:
        return "<catch_warnings>"


@final
class Warnings(Object, name="Warnings"):
    """Python's `warnings`, as a class: `Warnings.warn("careful")`.

    The names of Python 3.15's `warnings.__all__` ADR 191 keeps.
    `tests/test_types/test_warnings.py` holds the class to it, less the names
    that ADR leaves out, so a name a later Python adds fails the suite
    instead of going unmirrored.
    """

    __slots__ = ()

    catch_warnings = catch_warnings

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Warnings has no instances — send its functions to the class, "
            'as in Warnings.warn("careful")'
        )

    @staticmethod
    def warn(
        message: object,
        category: object = None,
        stacklevel: Int | int = 1,
        source: object = None,
    ) -> NoneClass:
        if isinstance(message, Warning):
            shown = message
        else:
            raw = _faithful(message)
            if not isinstance(raw, str):
                raise mirrors.TypeError(
                    "#warn's message must be a str or a Warning, "
                    f"got {article(type(message).__name__)}"
                )
            kind = _category(
                mirrors.UserWarning if _is_absent(category) else category, "warn"
            )
            # Built here rather than by Python, as an instance carries its
            # class: the one argument a filter set to "error" raises.
            shown = kind(raw)
        frame = _frame(an_int(stacklevel, "warn", "stacklevel", 1))
        registry: dict[str | tuple[str, type[Warning], int], int] | None = None
        if frame is None:
            filename, lineno, module = "<sys>", 0, "sys"
        else:
            filename, lineno, module = (
                frame.f_code.co_filename,
                frame.f_lineno or 0,
                _MODULE,
            )
            registry = frame.f_globals.setdefault("__warningregistry__", {})
        warnings.warn_explicit(
            shown,
            type(shown),
            filename,
            lineno,
            module,
            registry,
            source=None if _is_absent(source) else cast("Any", source),
        )
        return none

    @staticmethod
    def filterwarnings(  # noqa: PLR0913, PLR0917 — warnings's own parameters
        action: Str | str,
        message: Str | str = "",
        category: object = None,
        module: Str | str = "",
        lineno: Int | int = 0,
        append: Boolean | bool = False,
    ) -> NoneClass:
        warnings.filterwarnings(
            _action(action, "filterwarnings"),  # ty: ignore[invalid-argument-type]
            _text(message, "filterwarnings", "message", ""),
            _filtered(category, "filterwarnings"),
            _text(module, "filterwarnings", "module", ""),
            _lineno(lineno, "filterwarnings"),
            _unwrap_bool(append, False),
        )
        return none

    @staticmethod
    def simplefilter(
        action: Str | str,
        category: object = None,
        lineno: Int | int = 0,
        append: Boolean | bool = False,
    ) -> NoneClass:
        warnings.simplefilter(
            _action(action, "simplefilter"),  # ty: ignore[invalid-argument-type]
            _filtered(category, "simplefilter"),
            _lineno(lineno, "simplefilter"),
            _unwrap_bool(append, False),
        )
        return none

    @staticmethod
    def resetwarnings() -> NoneClass:
        warnings.resetwarnings()
        return none

    @staticmethod
    def deprecated(
        message: object,
        /,
        *,
        category: object = mirrors.DeprecationWarning,
        stacklevel: Int | int = 1,
    ) -> Block[..., object]:
        raw = _faithful(message)
        if not isinstance(raw, str):
            raise mirrors.TypeError(
                f"#deprecated's message must be a str, got {article(type(message).__name__)}"
            )
        kind = None if _is_absent(category) else _category(category, "deprecated")
        level = an_int(stacklevel, "deprecated", "stacklevel", 1)

        def mark(target: object) -> Block[..., object]:
            fn = target._fn if isinstance(target, Block) else target
            if not callable(fn) or isinstance(fn, type):
                got = (
                    f"the class {fn.__name__}"
                    if isinstance(fn, type)
                    else article(type(target).__name__)
                )
                raise mirrors.TypeError(
                    f"#deprecated's block expects a block or a method, got {got}"
                )

            def warned(*args: object, **kwargs: object) -> object:
                if kind is not None:
                    Warnings.warn(Str(raw), kind, level)
                return fn(*args, **kwargs)

            return Block(warned)

        return Block(mark)
