"""`Logging.config`: Python's `logging.config`, as a class held by `Logging`.

`dictConfig` and `fileConfig` name classes, streams and factories as text. The
text is looked up among what a program has in scope, never by an import
(`doc/adr/0360-logging-config-finds-what-a-text-names-in-the-program.md`).
"""

import ast
import configparser
import logging
import logging.config
import logging.handlers
import os
import pathlib
from types import LazyImportType
from typing import Any, Never, cast, final
lazy from collections.abc import Callable

from poop.types import mirrors
from poop.types._bridge import to_poop
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._scope import program_namespace
from poop.types._selectors import is_message
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.configparser_ import RawConfigParser
from poop.types.dict import Dict
from poop.types.file import File
from poop.types.list import List
from poop.types.logging_base import (
    Filter,
    Formatter,
    Handler,
    _answer,
    _kind,
    _native_filter,
    _optional_text,
    _twin,
)
from poop.types.logging_handlers import (
    MemoryHandler,
    QueueHandler,
    QueueListener,
    SMTPHandler,
    SysLogHandler,
)
from poop.types.none import NoneClass, none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.queue_ import Queue
from poop.types.tuple import Tuple

# --- what a text names --------------------------------------------------------


def _resolved(text: str) -> object:
    """What `text` names among what the program has in scope.

    A module goes by Python's name or by POOP's, `logging.StreamHandler` or
    `Logging.StreamHandler`, so a file written for Python configures a POOP
    program, and `__main__` is the program itself.
    """
    first, *rest = text.split(".")
    names = program_namespace() or {}
    if first == "__main__" and rest:
        first, *rest = rest
    elif first not in names:
        first = first.capitalize()
    if first not in names or not is_message(first):
        missing = text.removeprefix("__main__.").partition(".")[0]
        raise mirrors.ValueError(
            f"Cannot resolve {text!r}: this program has no {missing} in scope"
        )
    found = names[first]
    if isinstance(found, LazyImportType):
        found = found.resolve()
    for name in rest:
        held = getattr(found, name, MISSING) if is_message(name) else MISSING
        if held is MISSING:
            raise mirrors.ValueError(f"Cannot resolve {text!r}: {first} has no {name}")
        found = held
    return found


# --- between the configuration and the program's objects ----------------------


def _shown(value: object) -> Any:  # noqa: ANN401 — a POOP value of any class
    """A value of the configuration, as a program's class is handed it."""
    if isinstance(value, dict):
        return Dict._wrapping({_shown(k): _shown(value[k]) for k in value})
    if isinstance(value, (list, tuple)):
        # By position: a configuration's own list answers `cfg://` as it is read.
        items = [_shown(value[at]) for at in range(len(value))]
        return List(*items) if isinstance(value, list) else Tuple(*items)
    if isinstance(value, logging.Handler | logging.Formatter | logging.Filter):
        return _twin(value)
    if isinstance(value, type) and (made := getattr(value, "_poop_class", None)):
        return made
    return to_poop(value)


def _natives(value: object) -> object:
    """`_shown` the other way: the configuration a program gives, as Python's."""
    if isinstance(value, Dict):
        return {_natives(k): _natives(item) for k, item in value._data.items()}
    if isinstance(value, List):
        return [_natives(item) for item in value]
    if type(value) is Tuple:
        return tuple(_natives(item) for item in value)
    if isinstance(value, (Handler, Formatter, Filter, QueueListener)):
        return value._native
    if isinstance(value, type) and issubclass(value, Object):
        return _stand_in(value)
    return _faithful(value)


# The kinds of class Python's configurator treats each in its own way.
_KINDS: tuple[tuple[type, type], ...] = (
    (MemoryHandler, logging.handlers.MemoryHandler),
    (QueueHandler, logging.handlers.QueueHandler),
    (SMTPHandler, logging.handlers.SMTPHandler),
    (SysLogHandler, logging.handlers.SysLogHandler),
    (Handler, logging.Handler),
    (QueueListener, logging.handlers.QueueListener),
)


def _stand_in(poop_class: type) -> type:
    """A native class whose call builds `poop_class`, answering what it wraps.

    Python's configurator asks which kind of handler a class is before it
    calls it.
    """
    native = next((py for kind, py in _KINDS if issubclass(poop_class, kind)), object)

    def build(_cls: type, *args: object, **kwargs: object) -> object:
        return _built(poop_class, args, kwargs)

    return type(
        poop_class.__name__, (native,), {"__new__": build, "_poop_class": poop_class}
    )


def _built(
    factory: Callable[..., object], args: tuple[object, ...], kwargs: dict[str, Any]
) -> object:
    """What `factory`, a class or a block of the program's, answers, as Python's."""
    named = {name: _shown(value) for name, value in kwargs.items()}
    return _natives(factory(*map(_shown, args), **named))


def _filtering(value: object) -> object:
    """A filter as a logger takes it: Python's own, or a program's block or object."""
    if isinstance(value, logging.Filter):
        return value
    return _native_filter(value, "filters")


class _Configurator(logging.config.DictConfigurator):
    """Python's, building the program's handlers, formatters and filters."""

    def resolve(self, s: object) -> Any:  # noqa: ANN401 — whatever the text names
        if not isinstance(s, str):
            raise mirrors.TypeError(
                f"a class is named by a str, got {article(type(s).__name__)}"
            )
        return _natives(_resolved(s))

    def _called(self, config: Any) -> object:  # noqa: ANN401 — a configuration's own `dict`
        """What the factory under `()` answers, given the rest of `config`."""
        factory = config.pop("()")
        if not callable(factory):
            factory = self.resolve(factory)
        props = config.pop(".", None)
        kwargs = {
            key: config[key] for key in list(config) if logging.config.valid_ident(key)
        }
        if isinstance(factory, type) and hasattr(factory, "_poop_class"):
            made = factory(**kwargs)
        else:
            made = _built(factory, (), kwargs)
        _assign(made, props)
        return made

    def configure_custom(self, config: Any) -> object:  # noqa: ANN401 — as above
        return self._called(config)

    def configure_formatter(self, config: Any) -> object:  # noqa: ANN401 — as above
        if "()" in config:
            return super().configure_formatter(config)
        given = [
            config.get("format", None),
            config.get("datefmt", None),
            config.get("style", "%"),
        ]
        if "validate" in config:
            given.append(config["validate"])
        defaults = config.get("defaults", None)
        named = {} if defaults is None else {"defaults": defaults}
        name = config.get("class", None)
        made = _resolved(name) if name else Formatter
        return _built(cast("Callable[..., object]", made), tuple(given), named)

    def configure_filter(self, config: Any) -> object:  # noqa: ANN401 — as above
        if "()" in config:
            return _filtering(self._called(config))
        return _natives(Filter(_shown(config.get("name", ""))))

    def add_filters(self, filterer: Any, filters: Any) -> None:  # noqa: ANN401 — as above
        for given in filters:
            try:
                named = isinstance(given, str)
                found = self.config["filters"][given] if named else given
                filterer.addFilter(_filtering(found))
            except Exception as exc:
                raise mirrors.ValueError(f"Unable to add filter {given!r}") from exc

    def configure_handler(self, config: Any) -> object:  # noqa: ANN401 — as above
        # Python would write these on its own handler, past the program's.
        props = config.pop(".", None)
        try:
            made = super().configure_handler(config)
        except Exception:
            # A handler that waits for another is configured again.
            if props is not None:
                config["."] = props
            raise
        _assign(made, props)
        return made

    def _configure_queue_handler(self, klass: Any, **kwargs: Any) -> object:  # noqa: ANN401 — as above
        kwargs.setdefault("queue", Queue())
        kwargs.setdefault("listener", _stand_in(QueueListener))
        return cast("Any", super())._configure_queue_handler(klass, **kwargs)


def _assign(made: object, props: Any) -> None:  # noqa: ANN401 — a configuration's own `dict`
    target = made if isinstance(made, Object) else getattr(made, "_poop", None)
    for name in props or ():
        if not is_message(name):
            raise mirrors.ValueError(f"Not a name a program can assign: {name!r}")
        setattr(target, name, _shown(props[name]))


# --- a configuration written as an INI file -----------------------------------


def _worth(text: str) -> Any:  # noqa: ANN401 — a value of any kind
    """The value an `args`, `kwargs` or `defaults` option writes.

    Python runs the text as code. Here it is read: literals, and names of what
    is in scope, as in `(sys.stdout,)`.
    """
    try:
        return _value_of(ast.parse(text.strip(), mode="eval").body)
    except SyntaxError as exc:
        reraise_programs_own(exc)
        raise mirrors.ValueError(f"cannot read {text!r}: {exc.msg}") from None


def _value_of(node: ast.expr) -> Any:  # noqa: ANN401 — a value of any kind, one for each kind of node
    match node:
        case ast.Constant(value):
            return value
        case ast.Tuple(elts):
            return tuple(map(_value_of, elts))
        case ast.List(elts):
            return list(map(_value_of, elts))
        case ast.Dict(keys, values) if None not in keys:
            pairs = zip(cast("list[ast.expr]", keys), values, strict=True)
            return {_value_of(key): _value_of(value) for key, value in pairs}
        case ast.UnaryOp(ast.USub(), operand):
            return -_value_of(operand)
        case ast.Name() | ast.Attribute():
            return _faithful(_named(ast.unparse(node)))
    raise mirrors.ValueError(
        f"cannot read {ast.unparse(node)!r}: an option holds literals and names in scope"
    )


def _named(text: str) -> object:
    """`text` as `fileConfig` reads it: a name of `Logging`'s, or one in scope."""
    try:
        return _resolved(f"Logging.{text}")
    except ValueError:
        return _resolved(text)


def _listed(section: Any) -> list[str]:  # noqa: ANN401 — a section of Python's parser
    return [name.strip() for name in section.split(",")] if section else []


def _formatters(parser: configparser.RawConfigParser) -> dict[str, Any]:
    made: dict[str, Any] = {}
    for name in _listed(parser["formatters"]["keys"]):
        section = f"formatter_{name}"

        def read(option: str, fallback: Any = None, at: str = section) -> Any:  # noqa: ANN401 — an option's text
            return parser.get(at, option, raw=True, fallback=fallback)

        defaults = read("defaults")
        named = {} if defaults is None else {"defaults": _worth(defaults)}
        written = parser[section].get("class")
        made[name] = _built(
            cast("Callable[..., object]", _resolved(written) if written else Formatter),
            (read("format"), read("datefmt"), read("style", "%")),
            named,
        )
    return made


def _handlers(
    parser: configparser.RawConfigParser, formatters: dict[str, Any]
) -> dict[str, Any]:
    made: dict[str, Any] = {}
    targets: list[tuple[Any, str]] = []
    for name in _listed(parser["handlers"]["keys"]):
        section = parser[f"handler_{name}"]
        klass: Any = _named(section["class"])
        native: Any = _built(
            klass,
            _worth(section.get("args", "()")),
            _worth(section.get("kwargs", "{}")),
        )
        native.name = name
        if "level" in section:
            native.setLevel(section["level"])
        if section.get("formatter", ""):
            native.setFormatter(formatters[section["formatter"]])
        if isinstance(native, logging.handlers.MemoryHandler) and (
            target := section.get("target", "")
        ):
            targets.append((native, target))
        made[name] = native
    # A target may be written after the handler that names it.
    for native, target in targets:
        native.setTarget(made[target])
    return made


def _configure_from_file(
    parser: configparser.RawConfigParser, disable_existing: bool
) -> None:
    configuring: Any = logging.config
    formatters = _formatters(parser)
    with cast("Any", logging)._lock:
        configuring._clearExistingHandlers()
        handlers = _handlers(parser, formatters)
        configuring._install_loggers(parser, handlers, disable_existing)


def _parser(
    fname: object, defaults: object, encoding: str | None
) -> configparser.RawConfigParser:
    """The parser `fname` is, or one that has read the file it names."""
    if isinstance(fname, RawConfigParser):
        return fname._native
    given = None if _is_absent(defaults) else cast("Any", _natives(defaults))
    parser = configparser.ConfigParser(given)
    path = pathed(fname)
    raw = path._native if isinstance(path, PurePath) else _faithful(path)
    if isinstance(raw, str):
        file = pathlib.Path(raw)
        if not file.exists():
            raise mirrors.FileNotFoundError(f"{raw} doesn't exist")
        if not file.stat().st_size:
            raise mirrors.RuntimeError(f"{raw} is an empty file")
    elif not isinstance(raw, (os.PathLike, File)):
        raise mirrors.TypeError(
            "#fileConfig's fname must be a str, a Path, a file or a parser, "
            f"got {_kind(fname)}"
        )
    try:
        if isinstance(raw, File):
            parser.read_file(cast("Any", raw._file))
        else:
            parser.read(cast("Any", raw), encoding=encoding)
    except configparser.ParsingError as exc:
        reraise_programs_own(exc)
        raise mirrors.RuntimeError(f"{raw} is invalid: {exc}") from None
    return parser


# --- the module ---------------------------------------------------------------


@final
class ConfigModule(Object, name="Logging.config"):
    """Python's `logging.config`, as a class: `Logging.config.dictConfig({...})`."""

    __slots__ = ()

    DEFAULT_LOGGING_CONFIG_PORT = to_poop(logging.config.DEFAULT_LOGGING_CONFIG_PORT)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Logging.config has no instances — send its functions to the class, "
            'as in Logging.config.dictConfig({"version": 1})'
        )

    @staticmethod
    def dictConfig(config: Dict) -> NoneClass:
        if not isinstance(config, Dict):
            raise mirrors.TypeError(
                f"#dictConfig expects a dict, got {article(type(config).__name__)}"
            )
        configurator = _Configurator(cast("Any", _natives(config)))
        try:
            configurator.configure()
        except ValueError as exc:
            reraise_programs_own(exc)
            # The cause is the part that says what was wrong.
            raise mirrors.ValueError(str(exc)) from exc.__cause__
        return none

    @staticmethod
    def fileConfig(
        fname: object,
        defaults: object = None,
        disable_existing_loggers: object = None,
        encoding: object = None,
    ) -> NoneClass:
        parser = _parser(
            fname, defaults, _optional_text(encoding, "fileConfig", "encoding")
        )
        disabling = _unwrap_bool(disable_existing_loggers, True)
        try:
            _answer(_configure_from_file, parser, disabling)
        except configparser.Error as exc:
            reraise_programs_own(exc)
            raise mirrors.RuntimeError(str(exc)) from None
        return none
