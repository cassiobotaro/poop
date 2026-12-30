"""`Logging`, the injected class that mirrors Python's `logging` module.

Built as `Statistics` is
(`doc/adr/0142-logging-is-an-injected-class-mirroring-the-logging-module.md`):
the module's functions are messages of the class, its level constants are
attributes, and its classes (`Logger`, `Handler`, `StreamHandler`,
`FileHandler`, `NullHandler`, `Formatter`, `Filter`, `LogRecord` and
`LoggerAdapter`) are attributes a program builds and subclasses.

Each POOP object wraps the native one `logging` keeps, so a POOP logger and a
POOP handler are the ones `logging`'s own machinery walks. A program's
subclass overrides `emit`, `format` or `filter` as in Python: the native object
is a shim whose method hands the record to the POOP override when there is one.
"""

import contextlib
import logging
import string
import sys
import time
import traceback
import weakref
from collections.abc import Callable, Iterable, Mapping
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_block
from poop.types._bridge import to_poop, to_python
from poop.types._filelike import filelike
from poop.types._hooked import begun, crossing, past
from poop.types._internal import internal
from poop.types._live import Crossing, lent, live
from poop.types._message import article, poop_message
from poop.types._mixin import _Mixin
from poop.types._pathlike import pathed
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._settings import Setting, settled
from poop.types._shown import shown
from poop.types._taken import entered
from poop.types._unequal import overrides
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.block import _MethodBlock
from poop.types.boolean import false, to_boolean, true
from poop.types.datetime_ import Time
from poop.types.deque import Deque
from poop.types.dict import Dict
from poop.types.error import Error
from poop.types.exceptions import with_notes
from poop.types.file import File
from poop.types.frozen_dict import FrozenDict
from poop.types.frozen_set import FrozenSet
from poop.types.int import Int
from poop.types.list import List
from poop.types.mapping_proxy import entries_of
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.string import Str, _reject_field_access
from poop.types.traceback_ import program_calls, report
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass

# Gradual on purpose: typeshed types `logging`'s arguments as the natives a
# typed Python program passes, and which ones a POOP value holds is known only
# when it runs.
_logging: Any = logging


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _stacklevel(wanted: int) -> int:
    """The `stacklevel` that makes `logging` name the program's line.

    `logging` counts every frame outside its own file, so the POOP frames
    between the program's call and the native one would be named instead: the
    count runs from the caller of this function outward, past POOP's frames,
    to the `wanted`-th frame of the program.
    """
    frame = sys._getframe(1)
    level = 0
    while frame is not None:
        level += 1
        if not internal(frame.f_code.co_filename):
            wanted -= 1
            if wanted <= 0:
                return level
        frame = frame.f_back
    return level


def _text(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def _optional_text(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else _text(value, selector, role)


def _level(value: object, selector: str) -> int | str:
    """A level as `logging` takes it: an `int`, or the name of a level."""
    raw = _faithful(value)
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s level must be an int or a level name, got {_kind(value)}"
    )


def _an_int_level(value: object, selector: str) -> int:
    raw = _faithful(value)
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw
    raise mirrors.TypeError(f"#{selector}'s level must be an int, got {_kind(value)}")


def _answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is the native's
    """`fn`'s answer, with `logging`'s refusals raised as their mirrors.

    `logging` words a wrong value in its own sentences (`Unknown level: 'LOUD'`,
    `Invalid format '%(x' for '%' style`), which name no construct POOP
    forbids, so only the class changes (ADR 38). A failure on the disk is
    `Path`'s to word.
    """
    # circular: path_ is imported by this module's importers
    from poop.types.path_ import answer  # noqa: PLC0415

    try:
        return answer(fn, *args, **kwargs)
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(str(exc)) from None
    except KeyError as exc:
        reraise_programs_own(exc)
        raise mirrors.KeyError(*exc.args) from None


# --- the native shims ---------------------------------------------------------
#
# A native object knows its POOP twin through `_poop`; the twin is held weakly
# the other way round only by the cache below, so a logger `logging` keeps
# forever keeps its POOP twin alive with it.

_TWINS: weakref.WeakKeyDictionary[object, Object] = weakref.WeakKeyDictionary()


def _twin(native: object) -> Any:  # noqa: ANN401 — the twin's class follows the native's
    """The POOP object for a native logger, handler, formatter or filter."""
    if native is None:
        return none
    found = getattr(native, "_poop", None) or _TWINS.get(native)
    if found is not None:
        return found
    for native_cls, poop_cls in _WRAPPED:
        if isinstance(native, native_cls):
            return poop_cls._of(native)
    return none  # pragma: no cover — a program reaches only wrapped natives


def _formatted_exception(ei: Any) -> str:  # noqa: ANN401 — `logging`'s exc_info triple
    """An exception as a traceback of the program's own frames, in POOP's words.

    `logging` prints the whole of CPython's traceback, POOP's own frames
    included. A program's log names its own lines, and the failure the way an
    uncaught one is reported.
    """
    _, exc, tb = ei
    frames = [
        summary
        for summary in traceback.extract_tb(tb)
        if not internal(summary.filename)
    ]
    for summary in frames:
        if summary.name == "<lambda>":
            summary.name = "<block>"
    lines = ["Traceback (most recent call last):\n"]
    lines.extend(traceback.format_list(frames))
    name = _exc_name(exc)
    message = poop_message(exc)
    lines.append(with_notes(f"{name}: {message}" if message else name, exc))
    return "".join(lines).rstrip("\n")


def _exc_name(exc: BaseException) -> str:
    return Error(exc).kind().__name__


def _written(poop: object, name: str) -> bool:
    """Whether the program writes `name`, for the shim to send it there.

    A shim that `basicConfig` built has no POOP twin until a program asks for it.
    """
    return poop is not None and overrides(poop, name)


class _FormatterShim(logging.Formatter):
    _poop: Any

    def _reading(self, seconds: float | None) -> Any:  # noqa: ANN401 — a `struct_time`
        if self._poop is None:
            return time.localtime(seconds)
        written = next(
            vars(k)["converter"]
            for k in type(self._poop).__mro__
            if "converter" in vars(k)
        )
        # A clock of `Time`'s in the class body binds no formatter, as Python's
        # own functions bind none.
        if not isinstance(written, _MethodBlock):
            written = self._poop.converter
        return to_python(written(to_poop(seconds)))

    converter: Any = _reading

    def format(self, record: logging.LogRecord) -> str:
        if _written(self._poop, "format"):
            return _text_of(self._poop.format(LogRecord._of(record)), "format")
        return _formatted(self, record)

    def formatTime(self, record: logging.LogRecord, datefmt: str | None = None) -> str:
        if _written(self._poop, "formatTime"):
            answer = self._poop.formatTime(LogRecord._of(record), to_poop(datefmt))
            return _text_of(answer, "formatTime")
        return super().formatTime(record, datefmt)

    def formatMessage(self, record: logging.LogRecord) -> str:
        if _written(self._poop, "formatMessage"):
            answer = self._poop.formatMessage(LogRecord._of(record))
            return _text_of(answer, "formatMessage")
        return super().formatMessage(record)

    def formatException(self, ei: Any) -> str:  # noqa: ANN401 — `logging`'s name and triple
        if _written(self._poop, "formatException"):
            return _text_of(self._poop.formatException(Error(ei[1])), "formatException")
        return _formatted_exception(ei)

    def formatStack(self, stack_info: str) -> str:
        if _written(self._poop, "formatStack"):
            return _text_of(self._poop.formatStack(Str(stack_info)), "formatStack")
        return super().formatStack(stack_info)

    def usesTime(self) -> bool:
        if _written(self._poop, "usesTime"):
            return bool(self._poop.usesTime())
        return super().usesTime()


def _formatted(formatter: logging.Formatter, record: logging.LogRecord) -> str:
    """`logging`'s own `format`, with the traceback the formatter's to word.

    A logger leaves the traceback on the record as it hands it out, for the
    formatters `logging` builds itself. The first formatter to see the record
    decides its text, as in Python, where `exc_text` is empty until then.
    """
    if vars(record).pop("_worded", False) and _written(
        getattr(formatter, "_poop", None), "formatException"
    ):
        record.exc_text = None
    return logging.Formatter.format(formatter, record)


def _text_of(answer: object, selector: str) -> str:
    raw = _faithful(answer)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector} must answer a str, got {_kind(answer)}")


def _verdict(answer: object) -> logging.LogRecord | bool:
    """What a program's `filter` answers: whether the record passes, or another
    record to log in its place."""
    return answer._native if isinstance(answer, LogRecord) else bool(answer)


def _passed(answer: object) -> object:
    """`_verdict` the other way: what `logging`'s own `filter` answers."""
    if isinstance(answer, logging.LogRecord):
        return LogRecord._of(answer)
    return to_boolean(bool(answer))


class _FilterShim(logging.Filter):
    _poop: Any

    def filter(self, record: logging.LogRecord) -> Any:  # noqa: ANN401 — a bool or a record
        if _written(self._poop, "filter"):
            return _verdict(self._poop.filter(LogRecord._of(record)))
        return super().filter(record)


def _reported(record: logging.LogRecord) -> None:
    """`logging`'s own `handleError`, naming the program's frames and no other."""
    exc = sys.exception()
    if exc is None or not logging.raiseExceptions or not sys.stderr:
        return
    calls = program_calls()
    if calls:
        calls = f"Call stack:\n{calls}"
    else:
        calls = f"Logged from file {record.filename}, line {record.lineno}\n"
    try:
        written = f"Message: {record.msg!r}\nArguments: {record.args}\n"
    except RecursionError:
        raise
    except Exception:  # noqa: BLE001 — a program's `__repr__` may raise anything
        written = (
            "Unable to print the message and arguments - possible formatting "
            "error.\nUse the traceback above to help find the error.\n"
        )
    with contextlib.suppress(OSError):
        sys.stderr.write(f"--- Logging error ---\n{report(exc)}{calls}{written}")


class _HandlerMixin:
    """What `logging` sends a handler, handed to a program's override."""

    _poop: Any = None

    def _native_base(self) -> Any:  # noqa: ANN401 — `logging`'s handler
        """`logging`'s handler seen past the program's overrides, as `super()` sees it."""
        return super()

    def emit(self, record: logging.LogRecord) -> None:
        if _written(self._poop, "emit"):
            self._poop.emit(LogRecord._of(record))
            return
        self._native_base().emit(record)

    def handle(self, record: logging.LogRecord) -> Any:  # noqa: ANN401 — a bool or a record
        if _written(self._poop, "handle"):
            return _verdict(self._poop.handle(LogRecord._of(record)))
        return self._native_base().handle(record)

    def filter(self, record: logging.LogRecord) -> Any:  # noqa: ANN401 — a bool or a record
        if _written(self._poop, "filter"):
            return _verdict(self._poop.filter(LogRecord._of(record)))
        return self._native_base().filter(record)

    def format(self, record: logging.LogRecord) -> str:
        if _written(self._poop, "format"):
            return _text_of(self._poop.format(LogRecord._of(record)), "format")
        return self._native_base().format(record)

    def handleError(self, record: logging.LogRecord) -> None:
        if _written(self._poop, "handleError"):
            self._poop.handleError(LogRecord._of(record))
            return
        _reported(record)

    def createLock(self) -> None:
        if _written(self._poop, "createLock"):
            self._poop.createLock()
            return
        self._native_base().createLock()

    def acquire(self) -> None:
        if _written(self._poop, "acquire"):
            self._poop.acquire()
            return
        self._native_base().acquire()

    def release(self) -> None:
        if _written(self._poop, "release"):
            self._poop.release()
            return
        self._native_base().release()

    def flush(self) -> None:
        if _written(self._poop, "flush"):
            self._poop.flush()
            return
        self._native_base().flush()

    def close(self) -> None:
        if _written(self._poop, "close"):
            self._poop.close()
            return
        self._native_base().close()


def _shimmed(poop: Any, shim: type) -> Callable[..., None]:  # noqa: ANN401 — a mirror
    """The constructor of `poop`'s native handler, which `poop` holds already.

    Python's makes the lock through `createLock`, which a program overrides.
    """
    kind = settled(type(poop), shim)
    native = kind.__new__(kind)
    native._poop = poop
    poop._native = native
    return native.__init__


class _HandlerShim(_HandlerMixin, logging.Handler):
    pass


class _StreamHandlerShim(_HandlerMixin, logging.StreamHandler):
    pass


class _FileHandlerShim(_HandlerMixin, logging.FileHandler):
    pass


class _LastResort(_HandlerMixin, type(_logging.lastResort)):
    """Where a record goes when no logger on its way has a handler."""


class _NullHandlerShim(_HandlerMixin, logging.NullHandler):
    pass


class _LoggerShim(logging.Logger):
    _poop: Any

    def handle(self, record: logging.LogRecord) -> None:
        if _written(self._poop, "handle"):
            self._poop.handle(LogRecord._of(record))
            return
        super().handle(record)

    def filter(self, record: logging.LogRecord) -> Any:  # noqa: ANN401 — a bool or a record
        if _written(self._poop, "filter"):
            return _verdict(self._poop.filter(LogRecord._of(record)))
        return super().filter(record)

    def isEnabledFor(self, level: int) -> bool:
        if _written(self._poop, "isEnabledFor"):
            return bool(self._poop.isEnabledFor(Int(level)))
        return super().isEnabledFor(level)

    def getEffectiveLevel(self) -> int:
        if _written(self._poop, "getEffectiveLevel"):
            answer = self._poop.getEffectiveLevel()
            return _an_int_level(answer, "getEffectiveLevel")
        return super().getEffectiveLevel()

    def callHandlers(self, record: logging.LogRecord) -> None:
        if _written(self._poop, "callHandlers"):
            self._poop.callHandlers(LogRecord._of(record))
            return
        super().callHandlers(record)

    def findCaller(self, stack_info: bool = False, stacklevel: int = 1) -> Any:  # noqa: ANN401 — four values
        if _written(self._poop, "findCaller"):
            return to_python(
                self._poop.findCaller(to_boolean(stack_info), Int(stacklevel))
            )
        return super().findCaller(stack_info, stacklevel)

    def makeRecord(self, *fields: Any, **more: Any) -> logging.LogRecord:  # noqa: ANN401 — its ten fields
        if not _written(self._poop, "makeRecord"):
            return super().makeRecord(*fields, **more)
        *before, info = fields[:7]
        caught = none if not info or info[1] is None else Error(info[1])
        said = (*map(to_poop, before), caught, *map(to_poop, fields[7:]))
        return _record(self._poop.makeRecord(*said, **more), "makeRecord")


def _base(native: logging.Handler) -> Any:  # noqa: ANN401 — `logging`'s handler
    """What a mirror's own message sends: `logging`'s, never the override again."""
    return native._native_base() if isinstance(native, _HandlerMixin) else native


def _block_filter(
    block: Callable[..., object], given: object = None
) -> Callable[[logging.LogRecord], logging.LogRecord | bool]:
    """A block a program passes to `addFilter`, as the callable `logging` takes.

    `given` is what the program passed, when the block is one of its messages.
    """

    def native(record: logging.LogRecord) -> logging.LogRecord | bool:
        return _verdict(block(LogRecord._of(record)))

    cast("Any", native)._poop_block = block if given is None else given
    return native


def _native_filter(value: object, selector: str = "filters") -> object:
    if isinstance(value, Filter):
        return value._native
    # Python asks any object that answers `filter`, before one it can call.
    if type(value).__module__ == "__main__" and hasattr(value, "filter"):
        held: Any = value
        return _block_filter(held.filter, value)
    if callable(value):
        return _block_filter(value)
    raise mirrors.TypeError(
        f"#{selector} expects a filter or a block, got {_kind(value)}"
    )


def _native_handler(value: object) -> logging.Handler:
    if isinstance(value, Handler):
        return value._native
    raise mirrors.TypeError(f"#handlers expects a handler, got {_kind(value)}")


# What a logger or a handler keeps in its lists, as the program's own.
_FILTERS = Crossing(
    lambda native: getattr(native, "_poop_block", None) or _twin(native),
    _native_filter,
)
_HANDLERS = Crossing(lambda native: _twin(native), _native_handler)  # noqa: PLW0108 — a cache each read asks


class _Filterer(_Mixin, name="Filterer"):
    """`addFilter`, `removeFilter`, `filter` and `filters`, shared by loggers and
    handlers as `logging.Filterer` shares them."""

    __slots__ = ()

    _native: logging.Filterer

    def _native_filter(self, value: object, selector: str) -> object:
        for existing in self._native.filters:
            if getattr(existing, "_poop_block", MISSING) is value:
                return existing
        return _native_filter(value, selector)

    def addFilter(self, filter: object) -> NoneClass:  # noqa: A002 — `logging`'s names
        self._native.addFilter(cast("Any", self._native_filter(filter, "addFilter")))
        return none

    def removeFilter(self, filter: object) -> NoneClass:  # noqa: A002 — `logging`'s names
        self._native.removeFilter(
            cast("Any", self._native_filter(filter, "removeFilter"))
        )
        return none

    @property
    def filters(self) -> List:
        return live(self._native.filters, _FILTERS)


def _record(value: object, selector: str) -> logging.LogRecord:
    if isinstance(value, LogRecord):
        return value._native
    raise mirrors.TypeError(f"#{selector} expects a log record, got {_kind(value)}")


# --- LogRecord ----------------------------------------------------------------


def _field(name: str) -> property:
    """One of a record's fields, read and assigned as Python's is."""

    def read(self: LogRecord) -> object:
        try:
            value = getattr(self._native, name)
        except AttributeError as exc:
            reraise_programs_own(exc)
            raise mirrors.AttributeError(
                f"LogRecord has no {name} until a formatter has set it"
            ) from None
        return live(value)

    def write(self: LogRecord, value: object) -> None:
        setattr(self._native, name, lent(value))

    return property(read, write)


# A formatter asks a record for its message.
_RECORD_HOOKS = {"getMessage": crossing("getMessage")}


@final
class LogRecord(Object, name="LogRecord"):
    """One event a logger hands its handlers: `record.getMessage()`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: logging.LogRecord

    def __init__(  # noqa: PLR0913, PLR0917 — Python's signature
        self,
        name: Str,
        level: Int,
        pathname: Str,
        lineno: Int,
        msg: object,
        args: object,
        exc_info: object,
        func: Str | None = None,
        sinfo: Str | None = None,
    ) -> None:
        if not _is_absent(exc_info):
            raise mirrors.TypeError(
                "LogRecord's exc_info must be None — a logger sets it from the "
                "exception being handled"
            )
        begun(self, logging.LogRecord, _RECORD_HOOKS)(
            _text(name, "LogRecord", "name"),
            _an_int_level(level, "LogRecord"),
            _text(pathname, "LogRecord", "pathname"),
            _an_int(lineno, "LogRecord", "lineno"),
            _told(msg),
            cast("Any", _args(args)),
            None,
            _optional_text(func, "LogRecord", "func"),
            _optional_text(sinfo, "LogRecord", "sinfo"),
        )
        if type(self).__module__ == "__main__":
            # The program's own record, which its handlers are handed again.
            _TWINS[self._native] = self

    @classmethod
    def _of(cls, native: logging.LogRecord) -> LogRecord:
        if (own := _TWINS.get(native)) is not None:
            return cast("LogRecord", own)
        record = object.__new__(cls)
        record._native = native
        return record

    def getMessage(self) -> Str:
        return Str(_answer(past(self._native).getMessage))

    @property
    def exc_info(self) -> object:
        info = self._native.exc_info
        return none if not info or info[1] is None else Error(info[1])

    @exc_info.setter
    def exc_info(self, value: object) -> None:
        # A caught exception, or `None` for a record that prints no traceback.
        if not (_is_absent(value) or isinstance(value, (Error, BaseException))):
            raise mirrors.TypeError(
                "LogRecord's exc_info must be a caught exception or None, "
                f"got {_kind(value)}"
            )
        self._native.exc_info = _exc_triple(_exc_info(value, False))

    def __setattr__(self, name: str, value: object) -> None:
        # A record is the native one, so what a filter adds to it is what a
        # formatter's `%(ip)s` reads.
        field = isinstance(vars(LogRecord).get(name), property)
        if not (field or name.startswith("_")):
            setattr(self._native, name, lent(value))
            if type(self).__module__ != "__main__":
                return
        super().__setattr__(name, value)

    def __delattr__(self, name: str) -> None:
        added = vars(self._native)
        if name in added and not hasattr(LogRecord, name):
            del added[name]
            if name not in getattr(self, "__dict__", ()):
                return
        super().__delattr__(name)

    def __getattr__(self, name: str) -> object:
        # A field a program added through `extra`, read as Python reads it.
        if name.startswith("_"):
            raise AttributeError(name)
        native = object.__getattribute__(self, "_native")
        if name in vars(native):
            return live(vars(native)[name])
        raise AttributeError(name)

    # The fields, as `logging.LogRecord`'s attributes name them, read and
    # assigned as in Python.
    name = _field("name")
    msg = _field("msg")
    args = _field("args")
    levelname = _field("levelname")
    levelno = _field("levelno")
    pathname = _field("pathname")
    filename = _field("filename")
    module = _field("module")
    exc_text = _field("exc_text")
    stack_info = _field("stack_info")
    lineno = _field("lineno")
    funcName = _field("funcName")
    created = _field("created")
    msecs = _field("msecs")
    relativeCreated = _field("relativeCreated")
    thread = _field("thread")
    threadName = _field("threadName")
    processName = _field("processName")
    process = _field("process")
    taskName = _field("taskName")
    message = _field("message")
    asctime = _field("asctime")

    def __str__(self) -> str:
        native = self._native
        return (
            f"<LogRecord: {native.name}, {native.levelno}, {native.pathname}, "
            f'{native.lineno}, "{native.msg}">'
        )

    def __repr__(self) -> str:
        return str(self)


def _an_int(value: object, selector: str, role: str) -> int:
    raw = _faithful(value)
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be an int, got {_kind(value)}")


def _args(value: object) -> object:
    """A record's `args`: a tuple, or the one mapping `%(key)s` reads."""
    if _is_absent(value) or isinstance(value, (Tuple, Dict)):
        return lent(value)
    raise mirrors.TypeError(
        f"LogRecord's args must be a tuple or a dict, got {_kind(value)}"
    )


# --- Formatter and Filter -----------------------------------------------------

_STYLES = frozenset({"%", "{", "$"})


def _fields_checked(fmt: str | None, style: str) -> str | None:
    """`fmt`, once its `{` fields are known to read no attribute or item.

    The `{` style formats a record with `str.format`, which walks `.` and `[`
    at runtime: `{msg.__init__.__globals__}` would print what a dunder holds,
    reopening what `Str.format` closes for the same spelling. A template
    `str.format` cannot read is left to `logging`'s own check.
    """
    if fmt is not None and style == "{" and _readable(fmt):
        _reject_field_access(fmt)
    return fmt


def _readable(template: str) -> bool:
    try:
        list(string.Formatter().parse(template))
    except ValueError:
        return False
    return True


def _style(value: object, selector: str) -> str:
    style = "%" if _is_absent(value) else _text(value, selector, "style")
    if style not in _STYLES:
        raise mirrors.ValueError(f"Style must be one of: {','.join(sorted(_STYLES))}")
    return style


def _formatter_setting(name: str) -> property:
    """A formatter setting, read and assigned as Python's is."""

    def read(self: Formatter) -> object:
        return to_poop(getattr(self._native, name))

    def write(self: Formatter, value: object) -> None:
        setattr(self._native, name, _optional_text(value, "Formatter", name))

    return property(read, write)


class Formatter(Object, name="Formatter"):
    """How a record becomes text: `Logging.Formatter("%(levelname)s %(message)s")`."""

    __slots__ = ("__weakref__", "_converter", "_native")

    _native: _FormatterShim

    def __init__(
        self,
        fmt: Str | None = None,
        datefmt: Str | None = None,
        style: Str | None = None,
        validate: Boolean | None = None,
        *,
        defaults: Dict | None = None,
    ) -> None:
        native_defaults = None
        if not _is_absent(defaults):
            native_defaults = entered(defaults)
            if native_defaults is None:
                raise mirrors.TypeError(
                    f"#Formatter's defaults must be a dict, got {_kind(defaults)}"
                )
        chosen = _style(style, "Formatter")
        self._native = _answer(
            settled(type(self), _FormatterShim),
            _fields_checked(_optional_text(fmt, "Formatter", "fmt"), chosen),
            _optional_text(datefmt, "Formatter", "datefmt"),
            chosen,
            _unwrap_bool(validate, True),
            defaults=native_defaults,
        )
        self._native._poop = self

    @classmethod
    def _of(cls, native: logging.Formatter) -> Formatter:
        # A formatter `basicConfig` or a handler built natively: wrapped once,
        # its own `format` kept.
        formatter = object.__new__(cls)
        formatter._native = cast("_FormatterShim", native)
        _TWINS[native] = formatter
        return formatter

    def format(self, record: LogRecord) -> Str:
        return Str(_answer(_formatted, self._native, _record(record, "format")))

    def formatTime(self, record: LogRecord, datefmt: Str | None = None) -> Str:
        native = _record(record, "formatTime")
        return Str(
            _answer(
                logging.Formatter.formatTime,
                self._native,
                native,
                _optional_text(datefmt, "formatTime", "datefmt"),
            )
        )

    def formatMessage(self, record: LogRecord) -> Str:
        native = _record(record, "formatMessage")
        return Str(_answer(logging.Formatter.formatMessage, self._native, native))

    def formatException(self, ei: Error) -> Str:
        # The caught exception alone, which `record.exc_info` answers too: it
        # carries the class and the traceback Python's triple spells out.
        if not isinstance(ei, Error):
            raise mirrors.TypeError(
                f"#formatException expects a caught exception, got {_kind(ei)}"
            )
        return Str(_formatted_exception(_exc_triple(ei._exception)))

    def formatStack(self, stack_info: Str) -> Str:
        text = _text(stack_info, "formatStack", "stack_info")
        return Str(logging.Formatter.formatStack(self._native, text))

    def usesTime(self) -> Boolean:
        return to_boolean(logging.Formatter.usesTime(self._native))

    datefmt = _formatter_setting("datefmt")
    default_time_format = Setting(
        "default_time_format",
        lambda value, name: _optional_text(value, "Formatter", name),
        Str(logging.Formatter.default_time_format),
    )
    default_msec_format = Setting(
        "default_msec_format",
        lambda value, name: _optional_text(value, "Formatter", name),
        Str(cast("str", logging.Formatter.default_msec_format)),
    )

    @property
    def converter(self) -> object:
        """The clock's reading as a `struct_time`: `Time.localtime`, or the program's."""
        return getattr(self, "_converter", cast("Any", Time).localtime)

    @converter.setter
    def converter(self, value: object) -> None:
        self._converter = a_block(value, "Formatter", "a converter", param="seconds")

    def __str__(self) -> str:
        return f"<{type(self).__name__} {self._native._fmt!r}>"

    def __repr__(self) -> str:
        return str(self)


class Filter(Object, name="Filter"):
    """Which records pass, by logger name: `Logging.Filter("app.db")`."""

    __slots__ = ("__weakref__", "_native")

    _native: _FilterShim

    def __init__(self, name: Str | None = None) -> None:
        self._native = _FilterShim(_optional_text(name, "Filter", "name") or "")
        self._native._poop = self

    def filter(self, record: LogRecord) -> Boolean:
        native = _record(record, "filter")
        return to_boolean(bool(logging.Filter.filter(self._native, native)))

    @property
    def name(self) -> Str:
        return Str(self._native.name)

    @property
    def nlen(self) -> Int:
        return Int(self._native.nlen)

    def __str__(self) -> str:
        return f"<{type(self).__name__} {self._native.name!r}>"

    def __repr__(self) -> str:
        return str(self)


# --- handlers -----------------------------------------------------------------


def _stream(value: object, selector: str) -> object:
    """A stream a handler writes to: absent for standard error, or a `File`."""
    if _is_absent(value):
        return None
    if isinstance(value, File):
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        f"#{selector}'s stream must be a file, got {_kind(value)} — open one with "
        'Path("app.log").open("w")'
    )


class Handler(_Filterer, Object, name="Handler"):
    """Where records go. Subclass it and define `emit` to send them anywhere."""

    __slots__ = ("__weakref__", "_native")

    _native: Any

    def __init__(self, level: object = None) -> None:
        _shimmed(self, _HandlerShim)(_level_or_notset(level, "Handler"))

    @classmethod
    def _of(cls, native: logging.Handler) -> Handler:
        handler = object.__new__(cls)
        handler._native = native
        _TWINS[native] = handler
        return handler

    def emit(self, record: LogRecord) -> NoneClass:
        native = _record(record, "emit")
        if isinstance(self._native, _HandlerShim) or type(self) is Handler:
            raise mirrors.NotImplementedError(
                "emit must be implemented by Handler subclasses"
            )
        _base(self._native).emit(native)
        return none

    def handle(self, record: LogRecord) -> object:
        native = _record(record, "handle")
        return _passed(_answer(_base(self._native).handle, native))

    def handleError(self, record: LogRecord) -> NoneClass:
        _reported(_record(record, "handleError"))
        return none

    def format(self, record: LogRecord) -> Str:
        native = _record(record, "format")
        return Str(_answer(logging.Handler.format, self._native, native))

    def filter(self, record: LogRecord) -> object:
        return _passed(_base(self._native).filter(_record(record, "filter")))

    def setLevel(self, level: object) -> NoneClass:
        _answer(self._native.setLevel, _level(level, "setLevel"))
        return none

    def setFormatter(self, fmt: object) -> NoneClass:
        if _is_absent(fmt):
            self._native.setFormatter(None)
        elif isinstance(fmt, Formatter):
            self._native.setFormatter(fmt._native)
        else:
            raise mirrors.TypeError(
                f"#setFormatter expects a formatter, got {_kind(fmt)}"
            )
        return none

    def createLock(self) -> NoneClass:
        """Make the lock `acquire` holds, one for each handler."""
        _base(self._native).createLock()
        return none

    def acquire(self) -> NoneClass:
        _base(self._native).acquire()
        return none

    def release(self) -> NoneClass:
        _base(self._native).release()
        return none

    def flush(self) -> NoneClass:
        _answer(_base(self._native).flush)
        return none

    def close(self) -> NoneClass:
        _answer(_base(self._native).close)
        return none

    def get_name(self) -> object:
        return none if self._native.name is None else Str(self._native.name)

    def set_name(self, name: object) -> NoneClass:
        self._native.set_name(_optional_text(name, "set_name", "name"))
        return none

    @property
    def name(self) -> object:
        return self.get_name()

    @name.setter
    def name(self, value: object) -> None:
        self._native.set_name(_optional_text(value, "Handler", "name"))

    @property
    def level(self) -> Int:
        return Int(self._native.level)

    @property
    def formatter(self) -> object:
        return _twin(self._native.formatter)

    def __str__(self) -> str:
        return f"<{type(self).__name__} ({_logging.getLevelName(self._native.level)})>"

    def __repr__(self) -> str:
        return str(self)


def _level_or_notset(value: object, selector: str) -> int | str:
    return logging.NOTSET if _is_absent(value) else _level(value, selector)


class StreamHandler(Handler, name="StreamHandler"):
    """Writes each record to a stream: standard error, or an open `File`."""

    __slots__ = ()

    def __init__(self, stream: object = None) -> None:
        _shimmed(self, _StreamHandlerShim)(_stream(stream, "StreamHandler"))

    terminator = Setting(
        "terminator",
        lambda value, name: _text(value, "StreamHandler", name),
        Str(logging.StreamHandler.terminator),
    )

    def setStream(self, stream: object) -> object:
        previous = self._native.setStream(_stream(stream, "setStream"))
        return none if previous is None else Str(getattr(previous, "name", "<stream>"))

    def __str__(self) -> str:
        level = _logging.getLevelName(self._native.level)
        name = str(getattr(self._native.stream, "name", ""))
        return " ".join(filter(None, [f"<{type(self).__name__}", name, f"({level})>"]))


def _filename(value: object, selector: str) -> object:
    value = pathed(value)
    if isinstance(value, PurePath):
        return value._native
    return _text(value, selector, "filename")


class FileHandler(StreamHandler, name="FileHandler"):
    """Appends each record to a file on the disk, reached as `Path` reaches it."""

    __slots__ = ()

    def __init__(
        self,
        filename: object,
        mode: Str | None = None,
        encoding: Str | None = None,
        delay: Boolean | None = None,
        errors: Str | None = None,
    ) -> None:
        _answer(
            _shimmed(self, _FileHandlerShim),
            _filename(filename, "FileHandler"),
            _optional_text(mode, "FileHandler", "mode") or "a",
            _optional_text(encoding, "FileHandler", "encoding"),
            _unwrap_bool(delay, False),
            _optional_text(errors, "FileHandler", "errors"),
        )

    @property
    def baseFilename(self) -> Str:
        return Str(self._native.baseFilename)

    @property
    def mode(self) -> Str:
        return Str(self._native.mode)

    @property
    def encoding(self) -> object:
        return to_poop(self._native.encoding)

    @property
    def delay(self) -> Boolean:
        return to_boolean(self._native.delay)

    @property
    def errors(self) -> object:
        return to_poop(self._native.errors)

    def __str__(self) -> str:
        level = _logging.getLevelName(self._native.level)
        return f"<{type(self).__name__} {self._native.baseFilename} ({level})>"


class NullHandler(Handler, name="NullHandler"):
    """Drops every record: what a library adds so it never prints on its own."""

    __slots__ = ()

    def __init__(self, level: object = None) -> None:
        _shimmed(self, _NullHandlerShim)(_level_or_notset(level, "NullHandler"))


# --- Logger -------------------------------------------------------------------


def _exc_info(value: object, default: bool) -> object:
    """`exc_info` as `logging` takes it: a flag, or a caught exception."""
    if _is_absent(value):
        return default
    if isinstance(value, Error):
        return value._exception
    if isinstance(value, BaseException):
        return value
    return bool(value)


def _exc_triple(value: object) -> Any:  # noqa: ANN401 — `logging`'s exc_info triple
    if isinstance(value, BaseException):
        return (type(value), value, value.__traceback__)
    if value:
        triple = sys.exc_info()
        return None if triple[1] is None else triple
    return None


def _a_dict(extra: object) -> Dict:
    if isinstance(extra, Dict):
        return extra
    raise mirrors.TypeError(f"#log's extra must be a dict, got {_kind(extra)}")


def _extra(value: object) -> dict[str, object] | None:
    return None if _is_absent(value) else _fields_of(_a_dict(value)._data)


def _fields_of(given: Mapping[Any, Any]) -> dict[str, object]:
    """The fields a program gives a record, for the record to keep."""
    return {cast("str", to_python(key)): _told(value) for key, value in given.items()}


def _told(value: object) -> Any:  # noqa: ANN401 — as Python has it
    """What a message is told of: read by key or by position, or written whole."""
    if isinstance(value, (Deque, FrozenDict, FrozenSet)):
        return shown(value)
    return lent(value)


def _log_args(args: tuple[object, ...]) -> tuple[object, ...]:
    """A message's arguments as the natives `%` formats.

    A POOP `Int` would format under `%d` through its slots anyway; a `Dict`
    has to be a native mapping for `%(key)s`, so every argument crosses.
    """
    return tuple(map(_told, args))


class Logger(_Filterer, Object, name="Logger"):
    """A named channel for a program's messages: `Logging.getLogger("app")`."""

    __slots__ = ("__weakref__", "_native")

    _native: logging.Logger

    def __init__(self, name: Str, level: object = None) -> None:
        native = _LoggerShim(
            _text(name, "Logger", "name"), _level_or_notset(level, "Logger")
        )
        native._poop = self
        self._native = native

    @classmethod
    def _of(cls, native: logging.Logger) -> Logger:
        logger = object.__new__(cls)
        logger._native = native
        _TWINS[native] = logger
        return logger

    def _send(  # noqa: PLR0913, PLR0917 — `logging`'s keywords, one for one
        self,
        level: int,
        msg: object,
        args: tuple[object, ...],
        exc_info: object,
        stack_info: object,
        stacklevel: object,
        extra: object,
        *,
        default_exc_info: bool = False,
    ) -> NoneClass:
        if not self._native.isEnabledFor(level):
            return none
        wanted = (
            1 if _is_absent(stacklevel) else _an_int(stacklevel, "log", "stacklevel")
        )
        info = _exc_triple(_exc_info(exc_info, default_exc_info))
        sinfo = None
        if _unwrap_bool(stack_info, False):
            calls = program_calls(skipping=wanted - 1).removesuffix("\n")
            sinfo = f"Stack (most recent call last):\n{calls}"
        # `_log`'s three steps, taken here so the caller is the program's line
        # and a traceback is the program's frames whatever formats it.
        try:
            fn, lno, func, _ = self._native.findCaller(False, _stacklevel(wanted))
        except ValueError:  # pragma: no cover — `logging`'s own fallback
            fn, lno, func = "(unknown file)", 0, "(unknown function)"
        if func == "<lambda>":
            # A block, named as a traceback names it.
            func = "<block>"
        record = _answer(
            self._native.makeRecord,
            self._native.name,
            level,
            fn,
            lno,
            _told(msg),
            _log_args(args),
            info,
            func,
            _extra(extra),
            sinfo,
        )
        if info is not None:
            record.exc_text = _formatted_exception(info)
            record._worded = True
        self._native.handle(record)
        return none

    def debug(
        self,
        msg: object,
        *args: object,
        exc_info: object = None,
        stack_info: object = None,
        stacklevel: object = None,
        extra: object = None,
    ) -> NoneClass:
        return self._send(
            logging.DEBUG, msg, args, exc_info, stack_info, stacklevel, extra
        )

    def info(
        self,
        msg: object,
        *args: object,
        exc_info: object = None,
        stack_info: object = None,
        stacklevel: object = None,
        extra: object = None,
    ) -> NoneClass:
        return self._send(
            logging.INFO, msg, args, exc_info, stack_info, stacklevel, extra
        )

    def warning(
        self,
        msg: object,
        *args: object,
        exc_info: object = None,
        stack_info: object = None,
        stacklevel: object = None,
        extra: object = None,
    ) -> NoneClass:
        return self._send(
            logging.WARNING, msg, args, exc_info, stack_info, stacklevel, extra
        )

    def error(
        self,
        msg: object,
        *args: object,
        exc_info: object = None,
        stack_info: object = None,
        stacklevel: object = None,
        extra: object = None,
    ) -> NoneClass:
        return self._send(
            logging.ERROR, msg, args, exc_info, stack_info, stacklevel, extra
        )

    def exception(
        self,
        msg: object,
        *args: object,
        exc_info: object = None,
        stack_info: object = None,
        stacklevel: object = None,
        extra: object = None,
    ) -> NoneClass:
        return self._send(
            logging.ERROR,
            msg,
            args,
            exc_info,
            stack_info,
            stacklevel,
            extra,
            default_exc_info=True,
        )

    def critical(
        self,
        msg: object,
        *args: object,
        exc_info: object = None,
        stack_info: object = None,
        stacklevel: object = None,
        extra: object = None,
    ) -> NoneClass:
        return self._send(
            logging.CRITICAL, msg, args, exc_info, stack_info, stacklevel, extra
        )

    fatal = critical

    def log(  # noqa: PLR0913 — `logging`'s signature
        self,
        level: Int,
        msg: object,
        *args: object,
        exc_info: object = None,
        stack_info: object = None,
        stacklevel: object = None,
        extra: object = None,
    ) -> NoneClass:
        return self._send(
            _an_int_level(level, "log"),
            msg,
            args,
            exc_info,
            stack_info,
            stacklevel,
            extra,
        )

    def setLevel(self, level: object) -> NoneClass:
        _answer(self._native.setLevel, _level(level, "setLevel"))
        return none

    def getEffectiveLevel(self) -> Int:
        return Int(logging.Logger.getEffectiveLevel(self._native))

    def isEnabledFor(self, level: Int) -> Boolean:
        return to_boolean(
            logging.Logger.isEnabledFor(
                self._native, _an_int_level(level, "isEnabledFor")
            )
        )

    def addHandler(self, hdlr: object) -> NoneClass:
        self._native.addHandler(_handler(hdlr, "addHandler"))
        return none

    def removeHandler(self, hdlr: object) -> NoneClass:
        self._native.removeHandler(_handler(hdlr, "removeHandler"))
        return none

    def hasHandlers(self) -> Boolean:
        return to_boolean(self._native.hasHandlers())

    def handle(self, record: LogRecord) -> NoneClass:
        logging.Logger.handle(self._native, _record(record, "handle"))
        return none

    def filter(self, record: LogRecord) -> object:
        native = _record(record, "filter")
        return _passed(logging.Logger.filter(self._native, native))

    def callHandlers(self, record: LogRecord) -> NoneClass:
        """Hand the record to each handler on the logger's way to the root."""
        native = _record(record, "callHandlers")
        logging.Logger.callHandlers(self._native, native)
        return none

    def findCaller(
        self, stack_info: Boolean = false, stacklevel: Int | None = None
    ) -> Tuple:
        """The file, the line, the name and the stack of who sent the message."""
        found = logging.Logger.findCaller(
            self._native,
            _unwrap_bool(stack_info, False),
            _stacklevel(
                1
                if _is_absent(stacklevel)
                else _an_int(stacklevel, "findCaller", "stacklevel")
            ),
        )
        return to_poop(found)

    def makeRecord(  # noqa: PLR0913, PLR0917 — Python's own fields
        self,
        name: Str,
        level: Int,
        fn: Str,
        lno: Int,
        msg: object,
        args: object,
        exc_info: object,
        func: Str | None = None,
        extra: object = None,
        sinfo: Str | None = None,
    ) -> LogRecord:
        """The record of one event: what a program overrides to make its own."""
        native = _answer(
            logging.Logger.makeRecord,
            self._native,
            _text(name, "makeRecord", "name"),
            _an_int_level(level, "makeRecord"),
            _text(fn, "makeRecord", "fn"),
            _an_int(lno, "makeRecord", "lno"),
            _told(msg),
            _args(args),
            _exc_triple(_exc_info(exc_info, default=False)),
            _optional_text(func, "makeRecord", "func"),
            _extra(extra),
            _optional_text(sinfo, "makeRecord", "sinfo"),
        )
        return LogRecord._of(native)

    def getChild(self, suffix: Str) -> Logger:
        return _twin(self._native.getChild(_text(suffix, "getChild", "suffix")))

    def getChildren(self) -> FrozenSet:
        return FrozenSet(*(_twin(child) for child in self._native.getChildren()))

    @property
    def name(self) -> Str:
        return Str(self._native.name)

    @property
    def level(self) -> Int:
        return Int(self._native.level)

    @property
    def parent(self) -> object:
        return _twin(self._native.parent)

    @property
    def handlers(self) -> List:
        return live(self._native.handlers, _HANDLERS)

    @property
    def root(self) -> Logger:
        return _twin(logging.root)

    @property
    def propagate(self) -> Boolean:
        return to_boolean(self._native.propagate)

    @propagate.setter
    def propagate(self, value: object) -> None:
        self._native.propagate = bool(value)

    @property
    def disabled(self) -> Boolean:
        return to_boolean(self._native.disabled)

    @disabled.setter
    def disabled(self, value: object) -> None:
        self._native.disabled = bool(value)

    def __str__(self) -> str:
        level = _logging.getLevelName(self._native.getEffectiveLevel())
        return f"<{type(self).__name__} {self._native.name} ({level})>"

    def __repr__(self) -> str:
        return str(self)


def _handler(value: object, selector: str) -> logging.Handler:
    if isinstance(value, Handler):
        return value._native
    raise mirrors.TypeError(f"#{selector} expects a handler, got {_kind(value)}")


# --- LoggerAdapter ------------------------------------------------------------


def _processed(answered: object) -> tuple[object, dict[str, Any]]:
    """What `process` answered, as `logging` unpacks it into the next call."""
    if isinstance(answered, (Tuple, List)) and len(answered) == 2:
        msg, kwargs = answered
        if isinstance(kwargs, Dict):
            return msg, {
                _text(key, "process", "keyword"): value
                for key, value in kwargs._data.items()
            }
    raise mirrors.TypeError(
        f"#process must answer a (msg, kwargs) tuple, got {_kind(answered)}"
    )


class LoggerAdapter(Object, name="LoggerAdapter"):
    """A logger that adds to every message: `Logging.LoggerAdapter(log, {"user": "ana"})`.

    Written over the messages of the logger it holds, as `logging`'s is, so a
    subclass's `process` or `log` is the one used and one adapter may hold
    another (`doc/adr/0322-logging-answers-loggeradapter.md`).
    """

    __slots__ = ("__weakref__", "extra", "logger", "merge_extra")

    logger: Any
    extra: Any
    merge_extra: Any

    def __init__(
        self, logger: object, extra: object = none, merge_extra: object = false
    ) -> None:
        self.logger = logger
        self.extra = extra
        self.merge_extra = merge_extra

    def process(self, msg: object, kwargs: object) -> Tuple:
        if not isinstance(kwargs, Dict):
            raise mirrors.TypeError(
                f"#process's kwargs must be a dict, got {_kind(kwargs)}"
            )
        key = Str("extra")
        given = kwargs._data.get(key)
        if not self.merge_extra or _is_absent(given):
            kwargs._data[key] = self.extra
        elif not _is_absent(self.extra):
            kwargs._data[key] = Dict._wrapping(
                {**_a_dict(self.extra)._data, **_a_dict(given)._data}
            )
        return Tuple(cast("Object", msg), kwargs)

    def debug(self, msg: object, *args: object, **kwargs: object) -> NoneClass:
        self.log(Int(logging.DEBUG), msg, *args, **kwargs)
        return none

    def info(self, msg: object, *args: object, **kwargs: object) -> NoneClass:
        self.log(Int(logging.INFO), msg, *args, **kwargs)
        return none

    def warning(self, msg: object, *args: object, **kwargs: object) -> NoneClass:
        self.log(Int(logging.WARNING), msg, *args, **kwargs)
        return none

    def error(self, msg: object, *args: object, **kwargs: object) -> NoneClass:
        self.log(Int(logging.ERROR), msg, *args, **kwargs)
        return none

    def exception(
        self, msg: object, *args: object, exc_info: object = true, **kwargs: object
    ) -> NoneClass:
        self.log(Int(logging.ERROR), msg, *args, exc_info=exc_info, **kwargs)
        return none

    def critical(self, msg: object, *args: object, **kwargs: object) -> NoneClass:
        self.log(Int(logging.CRITICAL), msg, *args, **kwargs)
        return none

    def log(
        self, level: object, msg: object, *args: object, **kwargs: object
    ) -> NoneClass:
        if self.isEnabledFor(level):
            handed = Dict._wrapping(
                {Str(name): cast("Object", value) for name, value in kwargs.items()}
            )
            msg, natives = _processed(self.process(msg, handed))
            self.logger.log(level, msg, *args, **natives)
        return none

    def isEnabledFor(self, level: object) -> Boolean:
        return self.logger.isEnabledFor(level)

    def setLevel(self, level: object) -> NoneClass:
        self.logger.setLevel(level)
        return none

    def getEffectiveLevel(self) -> Int:
        return self.logger.getEffectiveLevel()

    def hasHandlers(self) -> Boolean:
        return self.logger.hasHandlers()

    @property
    def name(self) -> object:
        return self.logger.name

    def __str__(self) -> str:
        level = _logging.getLevelName(_faithful(self.getEffectiveLevel()))
        return f"<{type(self).__name__} {self.name} ({level})>"

    def __repr__(self) -> str:
        return str(self)


logging.lastResort = _LastResort(logging.WARNING)

# The natives `_twin` wraps, most specific first.
_WRAPPED: tuple[tuple[type, Any], ...] = (
    (logging.Logger, Logger),
    (logging.FileHandler, FileHandler),
    (logging.NullHandler, NullHandler),
    (logging.StreamHandler, StreamHandler),
    (logging.Handler, Handler),
    (logging.Formatter, Formatter),
    (logging.Filter, Filter),
)


# --- the module ---------------------------------------------------------------


def _handlers(value: object, selector: str) -> list[logging.Handler]:
    if not isinstance(value, Iterable) or isinstance(value, Str):
        raise mirrors.TypeError(
            f"#{selector}'s handlers must be a list of handlers, got {_kind(value)}"
        )
    return [_handler(handler, selector) for handler in value]


# How each of `basicConfig`'s keywords crosses to `logging`; the rest are text.
_BASIC_CONFIG: dict[str, Callable[[object, str], object]] = {
    "filename": _filename,
    "level": _level,
    "stream": _stream,
    "handlers": _handlers,
    "force": lambda value, _selector: bool(value),
    "style": _style,
    "filemode": lambda value, selector: _text(value, selector, "filemode"),
    "format": lambda value, selector: _text(value, selector, "format"),
    "datefmt": lambda value, selector: _text(value, selector, "datefmt"),
    "encoding": lambda value, selector: _text(value, selector, "encoding"),
    "errors": lambda value, selector: _text(value, selector, "errors"),
}


def _basic_config(given: dict[str, object]) -> dict[str, object]:
    natives: dict[str, object] = {}
    for name, value in given.items():
        if name not in _BASIC_CONFIG:
            raise mirrors.ValueError(f"Unrecognised argument(s): {name}")
        if not _is_absent(value):
            natives[name] = _BASIC_CONFIG[name](value, "basicConfig")
    _fields_checked(
        cast("str | None", natives.get("format")),
        cast("str", natives.get("style", "%")),
    )
    return natives


def _configure(given: dict[str, Any]) -> None:
    """`logging.basicConfig`, with the handler it builds being POOP's own.

    `logging` reports what fails inside a handler through the handler, so the
    one it would build by itself would print the interpreter's frames.
    """
    if given.pop("force", False):
        for handler in logging.root.handlers[:]:
            logging.root.removeHandler(handler)
            handler.close()
    chosen = "handlers" in given or {"stream", "filename"} <= given.keys()
    if not logging.root.handlers and not chosen:
        given["handlers"] = [_configured(given)]
    logging.basicConfig(**given)


def _configured(given: dict[str, Any]) -> logging.Handler:
    mode = given.pop("filemode", "a")
    encoding = given.pop("encoding", None)
    errors = given.pop("errors", "backslashreplace")
    stream = given.pop("stream", None)
    filename = given.pop("filename", None)
    if not filename:
        return _StreamHandlerShim(stream)
    if "b" in mode:
        errors = None
    return _FileHandlerShim(filename, mode, encoding=encoding, errors=errors)


def _root_send(
    level: int, msg: object, args: tuple[object, ...], **kwargs: object
) -> NoneClass:
    # `logging.debug` and its siblings configure the root logger on first use
    # when it has no handler, as `basicConfig()` would.
    if not logging.root.handlers:
        _configure({})
    root = cast("Logger", _twin(logging.root))
    return root._send(
        level,
        msg,
        args,
        kwargs.get("exc_info"),
        kwargs.get("stack_info"),
        kwargs.get("stacklevel"),
        kwargs.get("extra"),
        default_exc_info=bool(kwargs.get("default_exc_info")),
    )


@final
class Logging(Object, name="Logging"):
    """Python's `logging`, as a class: `Logging.getLogger("app").info("ready")`.

    `tests/test_types/test_logging.py` holds the class to `logging.__all__`:
    each name is either here or listed as left out, so a name a later Python
    adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    CRITICAL = Int(logging.CRITICAL)
    FATAL = Int(logging.FATAL)
    ERROR = Int(logging.ERROR)
    WARNING = Int(logging.WARNING)
    WARN = Int(logging.WARN)
    INFO = Int(logging.INFO)
    DEBUG = Int(logging.DEBUG)
    NOTSET = Int(logging.NOTSET)
    BASIC_FORMAT = Str(logging.BASIC_FORMAT)

    Logger = Logger
    Handler = Handler
    StreamHandler = StreamHandler
    FileHandler = FileHandler
    NullHandler = NullHandler
    Formatter = Formatter
    Filter = Filter
    LogRecord = LogRecord
    LoggerAdapter = LoggerAdapter

    # The logger every other one descends from.
    root = Logger._of(logging.root)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Logging has no instances — send its functions to the class, "
            'as in Logging.getLogger("app")'
        )

    @staticmethod
    def getLogger(name: object = None) -> Logger:
        return _twin(logging.getLogger(_optional_text(name, "getLogger", "name")))

    @staticmethod
    def basicConfig(
        **kwargs: object,
    ) -> NoneClass:
        _answer(_configure, _basic_config(kwargs))
        return none

    @staticmethod
    def debug(msg: object, *args: object, **kwargs: object) -> NoneClass:
        return _root_send(logging.DEBUG, msg, args, **kwargs)

    @staticmethod
    def info(msg: object, *args: object, **kwargs: object) -> NoneClass:
        return _root_send(logging.INFO, msg, args, **kwargs)

    @staticmethod
    def warning(msg: object, *args: object, **kwargs: object) -> NoneClass:
        return _root_send(logging.WARNING, msg, args, **kwargs)

    @staticmethod
    def error(msg: object, *args: object, **kwargs: object) -> NoneClass:
        return _root_send(logging.ERROR, msg, args, **kwargs)

    @staticmethod
    def exception(msg: object, *args: object, **kwargs: object) -> NoneClass:
        return _root_send(logging.ERROR, msg, args, default_exc_info=True, **kwargs)

    @staticmethod
    def critical(msg: object, *args: object, **kwargs: object) -> NoneClass:
        return _root_send(logging.CRITICAL, msg, args, **kwargs)

    fatal = critical

    @staticmethod
    def log(level: Int, msg: object, *args: object, **kwargs: object) -> NoneClass:
        return _root_send(_an_int_level(level, "log"), msg, args, **kwargs)

    @staticmethod
    def disable(level: object = None) -> NoneClass:
        logging.disable(
            logging.CRITICAL if _is_absent(level) else _an_int_level(level, "disable")
        )
        return none

    @staticmethod
    def getLevelName(level: object) -> object:
        return to_poop(_logging.getLevelName(_level(level, "getLevelName")))

    @staticmethod
    def getLevelNamesMapping() -> Dict:
        return to_poop(logging.getLevelNamesMapping())

    @staticmethod
    def addLevelName(level: Int, levelName: Str) -> NoneClass:  # noqa: N803 — `logging`'s names
        logging.addLevelName(
            _an_int_level(level, "addLevelName"),
            _text(levelName, "addLevelName", "levelName"),
        )
        return none

    @staticmethod
    def makeLogRecord(dict: object) -> LogRecord:  # noqa: A002 — `logging`'s names
        entries = entries_of(dict)
        if entries is None:
            raise mirrors.TypeError(f"#makeLogRecord expects a dict, got {_kind(dict)}")
        return LogRecord._of(logging.makeLogRecord(cast("Any", _fields_of(entries))))

    @staticmethod
    def getHandlerByName(name: Str) -> object:
        return _twin(logging.getHandlerByName(_text(name, "getHandlerByName", "name")))

    @staticmethod
    def getHandlerNames() -> FrozenSet:
        return FrozenSet(*(Str(name) for name in logging.getHandlerNames()))

    @staticmethod
    def shutdown() -> NoneClass:
        logging.shutdown()
        return none

    def __class_getitem__(
        cls, item: object
    ) -> Never:  # pragma: no cover — never reached
        raise mirrors.TypeError("Logging cannot be subscripted")
