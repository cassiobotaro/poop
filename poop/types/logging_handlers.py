"""`Logging.handlers`: Python's `logging.handlers`, as a class held by `Logging`.

Each handler wraps the one `logging.handlers` builds, as `Logging`'s own do
(`doc/adr/0359-logging-holds-handlers.md`). What Python's
handler sends itself beyond a plain handler's messages, `shouldRollover` or
`makePickle`, is listed beside its class, and reaches the program's override
(`doc/adr/0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md`).
"""

import http.client
import logging
import logging.handlers
import threading
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import a_block, an_int
from poop.types._bridge import to_poop, to_python
from poop.types._hooked import crossing, past
from poop.types._live import Crossing, lent, live
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._settings import Setting, opened
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.boolean import to_boolean
from poop.types.http_client import HTTPConnection, HTTPSConnection
from poop.types.int import Int
from poop.types.logging_base import (
    FileHandler,
    Handler,
    LogRecord,
    _answer,
    _base,
    _filename,
    _handler,
    _HandlerMixin,
    _optional_text,
    _record,
    _reported,
    _shimmed,
    _text,
    _text_of,
    _twin,
    _written,
)
from poop.types.none import none
from poop.types.object import Object
from poop.types.re_ import Pattern
from poop.types.socket_ import answered, bridge_native, data
from poop.types.ssl_ import a_context
from poop.types.string import Str
from poop.types.threading_ import _invoke_excepthook, _thread_of
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from poop.types.boolean import Boolean
    from poop.types.bytes import Bytes
    from poop.types.dict import Dict
    from poop.types.none import NoneClass


def _seen(value: object) -> Any:  # noqa: ANN401 — a POOP value of any class
    """What Python's handler sends or answers, as the program reads it."""
    if isinstance(value, logging.LogRecord):
        return LogRecord._of(value)
    if isinstance(value, logging.Handler):
        return _twin(value)
    return answered(value)


def _given(value: object) -> Any:  # noqa: ANN401 — a native of any class
    """`_seen` the other way: what the program answers, as Python's takes it."""
    if isinstance(value, (LogRecord, Handler, HTTPConnection)):
        return value._native
    return bridge_native(value)


def _hooks(*names: str) -> dict[str, Any]:
    return {name: crossing(name, _seen, _given) for name in names}


def _sent(handler: Handler, name: str, *args: object) -> Any:  # noqa: ANN401 — as `_seen`
    """What Python's own `name` answers, past the program's override of it."""
    return _seen(_answer(getattr(_base(handler._native), name), *args))


def _as_given(value: object, _name: str) -> object:
    return _given(value)


def _kept(name: str) -> Setting:
    """An attribute Python's handler holds as it was given."""
    return Setting(name, _as_given, read=_seen)


def _on_the_class(name: str, native: type) -> Setting:
    """An attribute whose default Python keeps on the class."""
    return Setting(name, _as_given, _seen(getattr(native, name)))


# --- handlers that change file ------------------------------------------------


class _RotatingMixin(_HandlerMixin):
    """`namer` and `rotator`, asked of the program's handler each time."""

    _namer: object = none
    _rotator: object = none

    def _asked_to_name(self) -> Any:  # noqa: ANN401 — a function, or none
        block = self._poop.namer
        if _is_absent(block):
            return None
        return lambda name: _text_of(block(Str(name)), "namer")

    def _asked_to_rotate(self) -> Any:  # noqa: ANN401 — a function, or none
        block = self._poop.rotator
        if _is_absent(block):
            return None
        return lambda source, dest: block(Str(source), Str(dest))

    # Read by Python's handler, which never writes them.
    namer: Any = property(_asked_to_name)
    rotator: Any = property(_asked_to_rotate)


class _BaseRotatingShim(_RotatingMixin, logging.handlers.BaseRotatingHandler):
    pass


class _RotatingShim(_RotatingMixin, logging.handlers.RotatingFileHandler):
    pass


class _TimedRotatingShim(_RotatingMixin, logging.handlers.TimedRotatingFileHandler):
    pass


class _WatchedShim(_HandlerMixin, logging.handlers.WatchedFileHandler):
    pass


_ROTATING = _hooks("shouldRollover", "doRollover", "rotation_filename", "rotate")


def _asked_block(name: str, role: str) -> property:
    """`namer` or `rotator`: a block the program gives, or none."""

    def read(self: BaseRotatingHandler) -> object:
        return getattr(self._native, f"_{name}")

    def write(self: BaseRotatingHandler, value: object) -> None:
        block = none if _is_absent(value) else a_block(value, name, role, param="name")
        setattr(self._native, f"_{name}", block)

    return property(read, write)


class BaseRotatingHandler(FileHandler, name="BaseRotatingHandler"):
    """What the two rotating handlers share: a subclass says when, and how."""

    __slots__ = ()

    def __init__(
        self,
        filename: object,
        mode: Str,
        encoding: Str | None = None,
        delay: Boolean | None = None,
        errors: Str | None = None,
    ) -> None:
        kind = "BaseRotatingHandler"
        _answer(
            _shimmed(self, _BaseRotatingShim, _ROTATING),
            _filename(filename, kind),
            _text(mode, kind, "mode"),
            _optional_text(encoding, kind, "encoding"),
            _unwrap_bool(delay, False),
            _optional_text(errors, kind, "errors"),
        )

    namer = _asked_block("namer", "a block naming a file")
    rotator = _asked_block("rotator", "a block moving a file")

    def rotation_filename(self, default_name: Str) -> Str:
        name = _text(default_name, "rotation_filename", "default_name")
        return _sent(self, "rotation_filename", name)

    def rotate(self, source: Str, dest: Str) -> NoneClass:
        return _sent(
            self,
            "rotate",
            _text(source, "rotate", "source"),
            _text(dest, "rotate", "dest"),
        )


class RotatingFileHandler(BaseRotatingHandler, name="RotatingFileHandler"):
    """Starts another file once this one would pass `maxBytes`."""

    __slots__ = ()

    def __init__(  # noqa: PLR0913, PLR0917 — Python's signature
        self,
        filename: object,
        mode: Str | None = None,
        maxBytes: Int | None = None,  # noqa: N803 — `logging`'s names
        backupCount: Int | None = None,  # noqa: N803 — `logging`'s names
        encoding: Str | None = None,
        delay: Boolean | None = None,
        errors: Str | None = None,
    ) -> None:
        kind = "RotatingFileHandler"
        _answer(
            _shimmed(self, _RotatingShim, _ROTATING),
            _filename(filename, kind),
            _optional_text(mode, kind, "mode") or "a",
            an_int(maxBytes, kind, "maxBytes", 0),
            an_int(backupCount, kind, "backupCount", 0),
            _optional_text(encoding, kind, "encoding"),
            _unwrap_bool(delay, False),
            _optional_text(errors, kind, "errors"),
        )

    maxBytes = _kept("maxBytes")
    backupCount = _kept("backupCount")

    def shouldRollover(self, record: LogRecord) -> Boolean:
        return _sent(self, "shouldRollover", _record(record, "shouldRollover"))

    def doRollover(self) -> NoneClass:
        return _sent(self, "doRollover")


def _a_pattern(value: object, name: str) -> object:
    if isinstance(value, Pattern):
        return value._native
    raise mirrors.TypeError(
        f"#{name} must be a pattern, got {article(type(value).__name__)}"
    )


class TimedRotatingFileHandler(BaseRotatingHandler, name="TimedRotatingFileHandler"):
    """Starts another file each second, minute, hour, day, midnight or week."""

    __slots__ = ()

    def __init__(  # noqa: PLR0913, PLR0917 — Python's signature
        self,
        filename: object,
        when: Str | None = None,
        interval: Int | None = None,
        backupCount: Int | None = None,  # noqa: N803 — `logging`'s names
        encoding: Str | None = None,
        delay: Boolean | None = None,
        utc: Boolean | None = None,
        atTime: object = None,  # noqa: N803 — `logging`'s names
        errors: Str | None = None,
    ) -> None:
        kind = "TimedRotatingFileHandler"
        hooks = _ROTATING | _hooks("computeRollover", "getFilesToDelete")
        _answer(
            _shimmed(self, _TimedRotatingShim, hooks),
            _filename(filename, kind),
            _optional_text(when, kind, "when") or "h",
            an_int(interval, kind, "interval", 1),
            an_int(backupCount, kind, "backupCount", 0),
            _optional_text(encoding, kind, "encoding"),
            _unwrap_bool(delay, False),
            _unwrap_bool(utc, False),
            to_python(none if atTime is None else atTime),
            _optional_text(errors, kind, "errors"),
        )

    when = _kept("when")
    backupCount = _kept("backupCount")
    utc = _kept("utc")
    atTime = _kept("atTime")
    interval = _kept("interval")
    suffix = _kept("suffix")
    dayOfWeek = _kept("dayOfWeek")
    rolloverAt = _kept("rolloverAt")
    extMatch = Setting(
        "extMatch", _a_pattern, read=lambda native: Pattern._of(cast("Any", native))
    )

    def computeRollover(self, currentTime: Int) -> Int:  # noqa: N803 — `logging`'s names
        return _sent(self, "computeRollover", _faithful(currentTime))

    def shouldRollover(self, record: LogRecord) -> Boolean:
        return _sent(self, "shouldRollover", _record(record, "shouldRollover"))

    def getFilesToDelete(self) -> object:
        return _sent(self, "getFilesToDelete")

    def doRollover(self) -> NoneClass:
        return _sent(self, "doRollover")


class WatchedFileHandler(FileHandler, name="WatchedFileHandler"):
    """Opens its file again once another program has moved or removed it."""

    __slots__ = ()

    def __init__(
        self,
        filename: object,
        mode: Str | None = None,
        encoding: Str | None = None,
        delay: Boolean | None = None,
        errors: Str | None = None,
    ) -> None:
        kind = "WatchedFileHandler"
        _answer(
            _shimmed(self, _WatchedShim, _hooks("reopenIfNeeded")),
            _filename(filename, kind),
            _optional_text(mode, kind, "mode") or "a",
            _optional_text(encoding, kind, "encoding"),
            _unwrap_bool(delay, False),
            _optional_text(errors, kind, "errors"),
        )

    dev = _kept("dev")
    ino = _kept("ino")

    def reopenIfNeeded(self) -> NoneClass:
        return _sent(self, "reopenIfNeeded")


# --- handlers that send records away ------------------------------------------


class _SocketMixin(_HandlerMixin):
    sock: Any
    closeOnError: bool

    def handleError(self, record: logging.LogRecord) -> None:
        if _written(self._poop, "handleError"):
            self._poop.handleError(LogRecord._of(record))
            return
        _dropped(self, record)


def _dropped(native: Any, record: logging.LogRecord) -> None:  # noqa: ANN401 — `logging`'s handler
    """Python's `SocketHandler.handleError`, reporting the program's frames alone."""
    if native.closeOnError and native.sock:
        native.sock.close()
        native.sock = None
    else:
        _reported(record)


class _SocketShim(_SocketMixin, logging.handlers.SocketHandler):
    pass


class _DatagramShim(_SocketMixin, logging.handlers.DatagramHandler):
    pass


class _SysLogShim(_HandlerMixin, logging.handlers.SysLogHandler):
    pass


class _SMTPShim(_HandlerMixin, logging.handlers.SMTPHandler):
    pass


class _HTTPShim(_HandlerMixin, logging.handlers.HTTPHandler):
    def mapLogRecord(self, record: logging.LogRecord) -> dict[str, Any]:
        # POOP's own note on the record is no field of it.
        fields = super().mapLogRecord(record)
        return {name: value for name, value in fields.items() if name != "_worded"}


class SocketHandler(Handler, name="SocketHandler"):
    """Sends each record, pickled, down a TCP connection it keeps open."""

    __slots__ = ()

    _SHIM: ClassVar[type] = _SocketShim

    def __init__(self, host: Str, port: object) -> None:
        hooks = _hooks("makeSocket", "createSocket", "send", "makePickle")
        kind = type(self).__name__
        _shimmed(self, self._SHIM, hooks)(
            _text(host, kind, "host"),
            an_int(port, kind, "port", None),
        )

    host = _kept("host")
    port = _kept("port")
    address = _kept("address")
    sock = _kept("sock")
    closeOnError = _kept("closeOnError")
    retryTime = _kept("retryTime")
    retryStart = _kept("retryStart")
    retryMax = _kept("retryMax")
    retryFactor = _kept("retryFactor")

    def makeSocket(self, timeout: object = None) -> object:
        wait = 1 if _is_absent(timeout) else _faithful(timeout)
        return _sent(self, "makeSocket", wait)

    def createSocket(self) -> NoneClass:
        return _sent(self, "createSocket")

    def send(self, s: Bytes) -> NoneClass:
        return _sent(self, "send", data(s, "send"))

    def makePickle(self, record: LogRecord) -> Bytes:
        return _sent(self, "makePickle", _record(record, "makePickle"))

    def handleError(self, record: LogRecord) -> NoneClass:
        _dropped(self._native, _record(record, "handleError"))
        return none


class DatagramHandler(SocketHandler, name="DatagramHandler"):
    """Sends each record, pickled, as one UDP datagram."""

    __slots__ = ()

    _SHIM = _DatagramShim

    def makeSocket(self) -> object:
        return _sent(self, "makeSocket")


_SYSLOG = logging.handlers.SysLogHandler


class SysLogHandler(Handler, name="SysLogHandler"):
    """Sends each record to a syslog server, over a network or a Unix socket."""

    __slots__ = ()

    # The priorities and the facilities, under the names Python has for them.
    locals().update(
        {
            name: Int(value)
            for name, value in vars(_SYSLOG).items()
            if name.startswith("LOG_")
        }
    )
    priority_names = _on_the_class("priority_names", _SYSLOG)
    facility_names = _on_the_class("facility_names", _SYSLOG)
    priority_map = _on_the_class("priority_map", _SYSLOG)
    ident = _on_the_class("ident", _SYSLOG)
    append_nul = _on_the_class("append_nul", _SYSLOG)

    def __init__(
        self,
        address: object = MISSING,
        facility: object = None,
        socktype: object = None,
        timeout: object = None,
    ) -> None:
        where = (
            ("localhost", logging.handlers.SYSLOG_UDP_PORT)
            if address is MISSING
            else _an_address(address, "SysLogHandler", "address")
        )
        hooks = _hooks("createSocket", "encodePriority", "mapPriority")
        _answer(
            _shimmed(self, _SysLogShim, hooks),
            where,
            _SYSLOG.LOG_USER if _is_absent(facility) else _given(facility),
            None if _is_absent(socktype) else _given(socktype),
            None if _is_absent(timeout) else _given(timeout),
        )

    address = _kept("address")
    facility = _kept("facility")
    socktype = _kept("socktype")
    timeout = _kept("timeout")
    socket = _kept("socket")
    unixsocket = _kept("unixsocket")

    def createSocket(self) -> NoneClass:
        return _sent(self, "createSocket")

    def encodePriority(self, facility: object, priority: object) -> Int:
        return _sent(self, "encodePriority", _given(facility), _given(priority))

    def mapPriority(self, levelName: Str) -> Str:  # noqa: N803 — `logging`'s names
        return _sent(self, "mapPriority", _text(levelName, "mapPriority", "levelName"))


def _an_address(value: object, selector: str, role: str) -> Any:  # noqa: ANN401 — a name, or a pair
    """Where a handler connects: a name, or a `(host, port)` pair."""
    raw = to_python(value)
    if isinstance(raw, str) or (isinstance(raw, (tuple, list)) and len(raw) == 2):
        return tuple(raw) if isinstance(raw, list) else raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or a (host, port) tuple, "
        f"got {article(type(value).__name__)}"
    )


class SMTPHandler(Handler, name="SMTPHandler"):
    """Mails each record."""

    __slots__ = ()

    def __init__(  # noqa: PLR0913, PLR0917 — Python's signature
        self,
        mailhost: object,
        fromaddr: Str,
        toaddrs: object,
        subject: Str,
        credentials: object = None,
        secure: object = None,
        timeout: object = 5.0,
    ) -> None:
        _shimmed(self, _SMTPShim, _hooks("getSubject"))(
            _an_address(mailhost, "SMTPHandler", "mailhost"),
            _text(fromaddr, "SMTPHandler", "fromaddr"),
            lent(toaddrs),
            _text(subject, "SMTPHandler", "subject"),
            None if _is_absent(credentials) else to_python(credentials),
            None if _is_absent(secure) else to_python(secure),
            to_python(timeout),
        )

    mailhost = _kept("mailhost")
    mailport = _kept("mailport")
    username = _kept("username")
    password = _kept("password")
    fromaddr = _kept("fromaddr")
    toaddrs = Setting("toaddrs", lambda value, _name: lent(value), read=live)
    subject = _kept("subject")
    secure = _kept("secure")
    timeout = _kept("timeout")

    def getSubject(self, record: LogRecord) -> Str:
        return _sent(self, "getSubject", _record(record, "getSubject"))


def _connected(value: object) -> Any:  # noqa: ANN401 — a connection of either kind
    """Python's connection as the program's, or the program's own back."""
    if isinstance(value, http.client.HTTPConnection):
        secure = isinstance(value, http.client.HTTPSConnection)
        connection: Any = object.__new__(HTTPSConnection if secure else HTTPConnection)
        connection._native = value
        return connection
    return _seen(value)


def _record_fields(fields: object) -> Any:  # noqa: ANN401 — a `Dict`
    """A record's fields for the program, its exception as the record answers it."""
    held = dict(cast("dict[str, object]", fields))
    info = cast("tuple[object, object, object] | None", held.pop("exc_info", None))
    shown = cast("Any", to_poop({}))
    for name, value in held.items():
        shown._data[Str(name)] = live(value)
    shown._data[Str("exc_info")] = none if not info else LogRecord._error_of(info)
    return shown


class HTTPHandler(Handler, name="HTTPHandler"):
    """Sends each record to a web server, as the fields of a form."""

    __slots__ = ()

    def __init__(  # noqa: PLR0913, PLR0917 — Python's signature
        self,
        host: Str,
        url: Str,
        method: Str | None = None,
        secure: Boolean | None = None,
        credentials: object = None,
        context: object = None,
    ) -> None:
        _answer(
            _shimmed(self, _HTTPShim, _hooks("mapLogRecord", "getConnection")),
            _text(host, "HTTPHandler", "host"),
            _text(url, "HTTPHandler", "url"),
            _optional_text(method, "HTTPHandler", "method") or "GET",
            _unwrap_bool(secure, False),
            None if _is_absent(credentials) else to_python(credentials),
            a_context(context, "HTTPHandler"),
        )

    host = _kept("host")
    url = _kept("url")
    method = _kept("method")
    secure = _kept("secure")
    credentials = _kept("credentials")

    def mapLogRecord(self, record: LogRecord) -> Dict:
        """The fields to send: every one of the record's, unless overridden."""
        native = _record(record, "mapLogRecord")
        return _record_fields(_base(self._native).mapLogRecord(native))

    def getConnection(self, host: Str, secure: Boolean) -> HTTPConnection:
        name = _text(host, "getConnection", "host")
        made = _base(self._native).getConnection(name, _unwrap_bool(secure, False))
        return _connected(made)


# --- handlers that hold records -----------------------------------------------


class _BufferingShim(_HandlerMixin, logging.handlers.BufferingHandler):
    pass


class _MemoryShim(_HandlerMixin, logging.handlers.MemoryHandler):
    pass


# The records a handler holds, as the program's own.
_RECORDS = Crossing(_seen, _given)


class BufferingHandler(Handler, name="BufferingHandler"):
    """Holds `capacity` records, then sends itself `flush`."""

    __slots__ = ()

    def __init__(self, capacity: Int) -> None:
        _shimmed(self, _BufferingShim, _hooks("shouldFlush"))(
            an_int(capacity, "BufferingHandler", "capacity")
        )

    capacity = _kept("capacity")
    buffer = Setting(
        "buffer",
        lambda value, _name: _records(value),
        read=lambda native: live(native, _RECORDS),
    )

    def shouldFlush(self, record: LogRecord) -> Boolean:
        return _sent(self, "shouldFlush", _record(record, "shouldFlush"))


def _records(value: object) -> list[object]:
    if not isinstance(value, cast("type", type(to_poop([])))):
        raise mirrors.TypeError(
            f"#buffer must be a list, got {article(type(value).__name__)}"
        )
    return [_record(item, "buffer") for item in cast("Any", value)]


class MemoryHandler(BufferingHandler, name="MemoryHandler"):
    """Holds records, and hands them to `target` when full or when one is grave."""

    __slots__ = ()

    def __init__(
        self,
        capacity: Int,
        flushLevel: object = None,  # noqa: N803 — `logging`'s names
        target: object = None,
        flushOnClose: Boolean | None = None,  # noqa: N803 — `logging`'s names
    ) -> None:
        _shimmed(self, _MemoryShim, _hooks("shouldFlush"))(
            an_int(capacity, "MemoryHandler", "capacity"),
            an_int(flushLevel, "MemoryHandler", "flushLevel", logging.ERROR),
            _a_target(target, "MemoryHandler"),
            _unwrap_bool(flushOnClose, True),
        )

    flushLevel = _kept("flushLevel")
    flushOnClose = _kept("flushOnClose")
    target = Setting("target", lambda value, name: _a_target(value, name), read=_seen)  # noqa: PLW0108 — defined below

    def setTarget(self, target: object) -> NoneClass:
        self._native.setTarget(_a_target(target, "setTarget"))
        return none


def _a_target(value: object, selector: str) -> logging.Handler | None:
    return None if _is_absent(value) else _handler(value, selector)


# --- records through a queue --------------------------------------------------


class _Queued:
    """The program's queue, as Python's handler and listener ask it.

    It holds the program's records, so one the program takes out by itself is
    a POOP value.
    """

    def __init__(self, poop: Any) -> None:  # noqa: ANN401 — a queue of any class
        self.poop = poop

    def put_nowait(self, item: object) -> None:
        self.poop.put_nowait(_seen(item))

    def get(self, block: bool = True) -> object:
        return _given(self.poop.get(to_boolean(block)))

    def __getattr__(self, name: str) -> Any:  # noqa: ANN401 — a message of the queue
        # `task_done`, which Python looks for on the queue first.
        if name == "task_done":
            return self.poop.task_done
        raise AttributeError(name)


def _a_queue(value: object, selector: str) -> _Queued:
    if all(callable(getattr(value, name, None)) for name in ("put_nowait", "get")):
        return _Queued(value)
    raise mirrors.TypeError(
        f"#{selector}'s queue must be a queue, got {article(type(value).__name__)}"
    )


_QUEUE = Setting("queue", _a_queue, read=lambda held: cast("_Queued", held).poop)


class _QueueShim(_HandlerMixin, logging.handlers.QueueHandler):
    pass


class QueueHandler(Handler, name="QueueHandler"):
    """Puts each record on a queue, for a `QueueListener` to handle elsewhere."""

    __slots__ = ()

    def __init__(self, queue: object) -> None:
        _shimmed(self, _QueueShim, _hooks("enqueue", "prepare"))(
            _a_queue(queue, "QueueHandler")
        )

    queue = _QUEUE
    listener = Setting(
        "listener",
        lambda value, _name: (
            value._native if isinstance(value, QueueListener) else None
        ),
        read=lambda native: getattr(native, "_poop", none),
    )

    def enqueue(self, record: object) -> NoneClass:
        return _sent(self, "enqueue", _given(record))

    def prepare(self, record: LogRecord) -> object:
        return _sent(self, "prepare", _record(record, "prepare"))


class _ListenerShim(logging.handlers.QueueListener):
    _poop: Any = None

    def _monitor(self) -> None:
        try:
            cast("Any", super())._monitor()
        except BaseException as exc:  # noqa: BLE001 — every error reaches the hook, as in Python
            _invoke_excepthook(exc, _thread_of(threading.current_thread()))


class QueueListener(Object, name="QueueListener"):
    """Takes records off a queue on a thread of its own, and hands them on."""

    __slots__ = ("__weakref__", "_native")

    _native: logging.handlers.QueueListener

    def __init__(
        self,
        queue: object,
        *handlers: object,
        respect_handler_level: Boolean | None = None,
    ) -> None:
        natives = [_handler(handler, "QueueListener") for handler in handlers]
        hooks = _hooks(
            "dequeue", "enqueue_sentinel", "handle", "prepare", "start", "stop"
        )
        opened(self, _ListenerShim, hooks)(
            cast("Any", _a_queue(queue, "QueueListener")),
            *natives,
            respect_handler_level=_unwrap_bool(respect_handler_level, False),
        )
        cast("Any", self._native)._poop = self

    queue = _QUEUE
    respect_handler_level = _kept("respect_handler_level")
    handlers = Setting(
        "handlers",
        lambda value, name: tuple(_handler(item, name) for item in cast("Any", value)),
        read=lambda natives: Tuple(*map(_seen, cast("Any", natives))),
    )

    def dequeue(self, block: Boolean) -> object:
        return _seen(past(self._native).dequeue(_unwrap_bool(block, True)))

    def enqueue_sentinel(self) -> NoneClass:
        past(self._native).enqueue_sentinel()
        return none

    def handle(self, record: object) -> NoneClass:
        past(self._native).handle(_given(record))
        return none

    def prepare(self, record: object) -> object:
        return _seen(past(self._native).prepare(_given(record)))

    def start(self) -> NoneClass:
        try:
            past(self._native).start()
        except RuntimeError as exc:
            reraise_programs_own(exc)
            raise mirrors.RuntimeError(str(exc)) from None
        return none

    def stop(self) -> NoneClass:
        past(self._native).stop()
        return none

    def __enter__(self) -> Self:
        self.start()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.stop()


@final
class HandlersModule(Object, name="Logging.handlers"):
    """Python's `logging.handlers`, as a class: `Logging.handlers.QueueHandler(queue)`.

    `NTEventLogHandler`, which writes to Windows' own log, is left out.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Logging.handlers has no instances — build one of its handlers, "
            'as in Logging.handlers.RotatingFileHandler("app.log")'
        )

    DEFAULT_TCP_LOGGING_PORT = Int(logging.handlers.DEFAULT_TCP_LOGGING_PORT)
    DEFAULT_UDP_LOGGING_PORT = Int(logging.handlers.DEFAULT_UDP_LOGGING_PORT)
    DEFAULT_HTTP_LOGGING_PORT = Int(logging.handlers.DEFAULT_HTTP_LOGGING_PORT)
    DEFAULT_SOAP_LOGGING_PORT = Int(logging.handlers.DEFAULT_SOAP_LOGGING_PORT)
    SYSLOG_UDP_PORT = Int(logging.handlers.SYSLOG_UDP_PORT)
    SYSLOG_TCP_PORT = Int(logging.handlers.SYSLOG_TCP_PORT)

    BaseRotatingHandler = BaseRotatingHandler
    RotatingFileHandler = RotatingFileHandler
    TimedRotatingFileHandler = TimedRotatingFileHandler
    WatchedFileHandler = WatchedFileHandler
    SocketHandler = SocketHandler
    DatagramHandler = DatagramHandler
    SysLogHandler = SysLogHandler
    SMTPHandler = SMTPHandler
    HTTPHandler = HTTPHandler
    BufferingHandler = BufferingHandler
    MemoryHandler = MemoryHandler
    QueueHandler = QueueHandler
    QueueListener = QueueListener
