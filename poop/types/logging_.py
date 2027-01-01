"""`Logging`, the injected class that mirrors Python's `logging` module.

Built as `Statistics` is
(`doc/adr/0142-logging-is-an-injected-class-mirroring-the-logging-module.md`):
the module's functions are messages of the class, its level constants are
attributes, and its classes (`Logger`, `Handler`, `StreamHandler`,
`FileHandler`, `NullHandler`, `Formatter`, `Filter`, `LogRecord` and
`LoggerAdapter`) are attributes a program builds and subclasses.

`Logging.handlers` and `Logging.config` are Python's two submodules
(`doc/adr/0359-logging-holds-handlers.md`,
`doc/adr/0360-logging-config-finds-what-a-text-names-in-the-program.md`).
"""

import logging
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._bridge import to_poop
from poop.types._unwrap import _is_absent
from poop.types.frozen_set import FrozenSet
from poop.types.int import Int
from poop.types.logging_base import (
    FileHandler,
    Filter,
    Formatter,
    Handler,
    Logger,
    LoggerAdapter,
    LogRecord,
    NullHandler,
    StreamHandler,
    _an_int_level,
    _answer,
    _fields_checked,
    _fields_of,
    _FileHandlerShim,
    _filename,
    _handler,
    _kind,
    _level,
    _logging,
    _optional_text,
    _stream,
    _StreamHandlerShim,
    _style,
    _text,
    _twin,
)
from poop.types.logging_config import ConfigModule
from poop.types.logging_handlers import HandlersModule
from poop.types.mapping_proxy import entries_of
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    from poop.types.dict import Dict
    from poop.types.none import NoneClass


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

    handlers = HandlersModule
    config = ConfigModule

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
        _answer(
            logging.disable,
            logging.CRITICAL if _is_absent(level) else _level(level, "disable"),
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
