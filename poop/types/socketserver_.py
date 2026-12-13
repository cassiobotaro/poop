"""`Socketserver`, the injected class that mirrors Python's `socketserver` module.

Built as `Http.server` is
(`doc/adr/0255-socketserver-serves-through-a-program-s-handler-class.md`): a
program subclasses `BaseRequestHandler`, `StreamRequestHandler` or
`DatagramRequestHandler` and answers `handle`; the server builds one native
handler per request and hands it to a fresh instance of the program's class.
The native handler's `setup`, `handle` and `finish` are sent to that
instance, whose own `setup` and `finish`, when the class does not override
them, are Python's.

A server reads its settings, `allow_reuse_address` and the rest, off the
program's subclass when there is one, as Python reads them off the class.
`request` is a `socket` for a stream and a `(bytes, socket)` tuple for a
datagram, as in Python; a `socket` answers the messages a handler sends one.
"""

import socketserver
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._network import a_str_or_bytes, an_address
from poop.types._raw import _faithful
from poop.types.boolean import Boolean, to_boolean
from poop.types.bytes import Bytes
from poop.types.file import File
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.string import Str
from poop.types.tuple import Tuple
from poop.types.urllib_request import _kind, answer

if TYPE_CHECKING:
    import socket
    from collections.abc import Callable

    from poop.types.none import NoneClass


def _address(native: object) -> object:
    """An address as a program reads it: `(host, port)`, or a Unix socket's path."""
    if isinstance(native, tuple):
        return Tuple(Str(native[0]), Int(native[1]))
    if isinstance(native, bytes):
        return Bytes(native)
    return Str(str(native))


def _request(native: object) -> object:
    """A request as a program reads it: a stream's `socket`, a datagram's tuple."""
    if isinstance(native, tuple):
        data, sock = native
        return Tuple(Bytes(data), Socket._of(sock))
    return Socket._of(cast("socket.socket", native))


def _native_request(value: object, selector: str) -> object:
    """The native request behind what `_request` answered, or POOP's refusal."""
    if isinstance(value, Socket):
        return value._native
    if isinstance(value, Tuple) and len(value) == 2:
        data, sock = value
        if isinstance(sock, Socket):
            return (_data(data, selector), sock._native)
    raise mirrors.TypeError(
        f"#{selector}'s request must be the one the server handed, got {_kind(value)}"
    )


def _data(value: object, selector: str) -> bytes:
    raw = _faithful(value)
    if isinstance(raw, bytes):
        return raw
    raise mirrors.TypeError(f"#{selector}'s data must be a bytes, got {_kind(value)}")


@final
class Socket(Object, name="socket"):
    """The connection a handler answers: `self.request.sendall(b"hi")`.

    Built only by a server, for a handler; it answers the messages a handler
    sends a connection, and is not a way to open one.
    """

    __slots__ = ("_native",)

    _native: socket.socket

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "socket has no constructor — a server hands one to its handler, "
            "as self.request"
        )

    @classmethod
    def _of(cls, native: socket.socket) -> Socket:
        sock = object.__new__(cls)
        sock._native = native
        return sock

    def recv(self, bufsize: Int) -> Bytes:
        return Bytes(answer(self._native.recv, an_int(bufsize, "recv", "bufsize")))

    def send(self, data: Bytes) -> Int:
        return Int(answer(self._native.send, _data(data, "send")))

    def sendall(self, data: Bytes) -> NoneClass:
        answer(self._native.sendall, _data(data, "sendall"))
        return none

    def sendto(self, data: Bytes, address: object) -> Int:
        native = to_python(address)
        if not isinstance(native, str):
            native = an_address(address, "sendto", "address")
        return Int(answer(self._native.sendto, _data(data, "sendto"), native))

    def getpeername(self) -> object:
        return _address(answer(self._native.getpeername))

    def getsockname(self) -> object:
        return _address(answer(self._native.getsockname))

    def __str__(self) -> str:
        return "<socket>"


# --- handlers ------------------------------------------------------------

_MISSING = object()


def _static(poop_class: type, name: str) -> object:
    """`name` as the class body set it: a POOP class refuses an instance message."""
    for klass in poop_class.__mro__:
        if name in vars(klass):
            return vars(klass)[name]
    return _MISSING


def _settings(poop_class: type, names: tuple[str, ...]) -> dict[str, object]:
    """The class attributes Python reads, as the program's class set them."""
    found: dict[str, object] = {}
    for name in names:
        value = _static(poop_class, name)
        # A mirror's own attribute, such as a server's `timeout`, is no setting.
        if value is not _MISSING and not isinstance(value, property):
            found[name] = to_python(value)
    return found


class BaseRequestHandler(Object, name="BaseRequestHandler"):
    """What a program subclasses to answer a request: `def handle(self): ...`."""

    __slots__ = ("_native",)

    _native: Any
    _native_base: ClassVar[type[socketserver.BaseRequestHandler]] = (
        socketserver.BaseRequestHandler
    )
    _settings: ClassVar[tuple[str, ...]] = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            f"{cls.__name__} has no constructor — a server builds one per request, "
            'as in Socketserver.TCPServer(("127.0.0.1", 9000), MyHandler)'
        )

    @classmethod
    def _of(cls, native: object) -> Self:
        handler = object.__new__(cls)
        handler._native = native
        return handler

    @property
    def request(self) -> object:
        return _request(self._native.request)

    @property
    def client_address(self) -> object:
        return _address(self._native.client_address)

    @property
    def server(self) -> object:
        return vars(self._native.server)["_poop"]

    def setup(self) -> NoneClass:
        type(self)._native_base.setup(self._native)
        return none

    def handle(self) -> NoneClass:
        return none

    def finish(self) -> NoneClass:
        type(self)._native_base.finish(self._native)
        return none


class StreamRequestHandler(BaseRequestHandler, name="StreamRequestHandler"):
    """A handler that reads `rfile` and writes `wfile`, binary `File`s over the connection."""

    __slots__ = ()

    _native_base = socketserver.StreamRequestHandler
    _settings = ("rbufsize", "wbufsize", "timeout", "disable_nagle_algorithm")

    rbufsize: ClassVar[object] = Int(socketserver.StreamRequestHandler.rbufsize)
    wbufsize: ClassVar[object] = Int(socketserver.StreamRequestHandler.wbufsize)
    timeout: ClassVar[object] = none
    disable_nagle_algorithm: ClassVar[object] = to_poop(False)

    @property
    def rfile(self) -> File:
        return File._of(self._native.rfile, binary=True)

    @property
    def wfile(self) -> File:
        return File._of(self._native.wfile, binary=True)

    @property
    def connection(self) -> Socket:
        return Socket._of(self._native.connection)


class DatagramRequestHandler(BaseRequestHandler, name="DatagramRequestHandler"):
    """A handler that reads the datagram from `rfile` and answers it through `wfile`."""

    __slots__ = ()

    _native_base = socketserver.DatagramRequestHandler

    @property
    def packet(self) -> Bytes:
        return Bytes(self._native.packet)

    @property
    def socket(self) -> Socket:
        return Socket._of(self._native.socket)

    @property
    def rfile(self) -> File:
        return File._of(self._native.rfile, binary=True)

    @property
    def wfile(self) -> File:
        return File._of(self._native.wfile, binary=True)


def _native_handler(poop_class: type[BaseRequestHandler]) -> type:
    """A subclass of Python's handler that hands each request to `poop_class`."""
    base: Any = poop_class._native_base

    def init(self: Any, *args: object) -> None:  # noqa: ANN401 — Python's handler
        vars(self)["_poop"] = poop_class._of(self)
        base.__init__(self, *args)

    namespace: dict[str, object] = {
        "__init__": init,
        **_settings(poop_class, poop_class._settings),
    }
    for step in ("setup", "handle", "finish"):

        def send(self: Any, _step: str = step) -> None:  # noqa: ANN401 — Python's handler
            getattr(vars(self)["_poop"], _step)()

        namespace[step] = send
    return type(f"_Native{poop_class.__name__}", (base,), namespace)


def _handler_class(value: object, selector: str) -> type:
    if isinstance(value, type) and issubclass(value, BaseRequestHandler):
        return _native_handler(value)
    raise mirrors.TypeError(
        f"#{selector}'s RequestHandlerClass must be a subclass of "
        f"BaseRequestHandler, got {_kind(value)}"
    )


# --- servers -------------------------------------------------------------

_SERVER_SETTINGS = (
    "allow_reuse_address",
    "allow_reuse_port",
    "request_queue_size",
    "timeout",
    "max_packet_size",
    "daemon_threads",
    "block_on_close",
    "max_children",
)


# What a native server calls on itself that a program's subclass overrides,
# each with the kinds of what it is handed: a request, a client address, or
# nothing (ADR 323).
_HOOKS: dict[str, tuple[str, ...]] = {
    "server_bind": (),
    "server_activate": (),
    "verify_request": ("request", "address"),
    "process_request": ("request", "address"),
    "finish_request": ("request", "address"),
    "handle_error": ("request", "address"),
    "shutdown_request": ("request",),
    "close_request": ("request",),
    "handle_timeout": (),
    "service_actions": (),
}


def _overridden(poop_class: type, name: str) -> bool:
    """Whether a class the program wrote, not a mirror, answers `name`."""
    owner = next((k for k in poop_class.__mro__ if name in vars(k)), None)
    return owner is not None and owner.__module__ != __name__


def _hook(name: str, kinds: tuple[str, ...]) -> Callable[..., object]:
    """A native server's `name`, sent to the program's server with POOP values."""

    def call(self: Any, *args: object) -> object:  # noqa: ANN401 — Python's server
        values = [
            _request(arg) if kind == "request" else _address(arg)
            for kind, arg in zip(kinds, args, strict=True)
        ]
        answered = getattr(vars(self)["_poop"], name)(*values)
        return bool(to_python(answered)) if name == "verify_request" else None

    call.__name__ = name
    return call


class BaseServer(Object, name="BaseServer"):
    """What every server answers; a program builds one of its subclasses."""

    __slots__ = ("_native",)

    _native: Any
    _native_class: ClassVar[type | None] = None
    _unix: ClassVar[bool] = False

    def __init__(
        self,
        server_address: object,
        RequestHandlerClass: object,  # noqa: N803 — Python's name
        bind_and_activate: object = True,
    ) -> None:
        klass = type(self)
        selector = next(k.__name__ for k in klass.__mro__ if "_native_class" in vars(k))
        native_class = klass._native_class
        if native_class is None:
            raise mirrors.TypeError(
                "BaseServer has no constructor — build one of its subclasses, "
                'as in Socketserver.TCPServer(("127.0.0.1", 9000), MyHandler)'
            )
        mixins = tuple(
            mixin
            for k in klass.__mro__
            if (mixin := vars(k).get("_native_mixin")) is not None
            and not issubclass(native_class, mixin)
        )
        hooks = {
            name: _hook(name, kinds)
            for name, kinds in _HOOKS.items()
            if _overridden(klass, name)
        }
        # Always a class of the server's own, so a mirror's hook sends the
        # native one past it, as `super()` does, never back to the override.
        native_class = type(
            f"_Native{klass.__name__}",
            (*mixins, native_class),
            {**_settings(klass, _SERVER_SETTINGS), **hooks},
        )
        # Bound and activated once the native knows its program's server, so
        # an override of `server_bind` or `server_activate` is the one called,
        # as Python's own `__init__` does it.
        self._native = answer(
            native_class,
            self._address(server_address, selector),
            _handler_class(RequestHandlerClass, selector),
            False,
        )
        vars(self._native)["_poop"] = self
        if bool(to_python(bind_and_activate)):
            try:
                answer(self._native.server_bind)
                answer(self._native.server_activate)
            except BaseException:
                self.server_close()
                raise

    def _base(self) -> Any:  # noqa: ANN401 — Python's server
        """The native server seen past the program's overrides, as `super()` sees it."""
        return super(type(self._native), self._native)

    def _address(self, value: object, selector: str) -> object:
        if not type(self)._unix:
            return an_address(value, selector, "server_address")
        if isinstance(value, PurePath):
            return str(value)
        return a_str_or_bytes(value, selector, "server_address")

    @property
    def server_address(self) -> object:
        return _address(self._native.server_address)

    @property
    def timeout(self) -> object:
        return to_poop(self._native.timeout)

    @timeout.setter
    def timeout(self, value: object) -> None:
        raw = to_python(value)
        if raw is not None and (
            not isinstance(raw, int | float) or isinstance(raw, bool)
        ):
            raise mirrors.TypeError(
                f"#timeout must be an int, a float or none, got {_kind(value)}"
            )
        self._native.timeout = raw

    def serve_forever(self, poll_interval: object = 0.5) -> NoneClass:
        raw = to_python(poll_interval)
        if not isinstance(raw, int | float) or isinstance(raw, bool):
            raise mirrors.TypeError(
                "#serve_forever's poll_interval must be an int or a float, "
                f"got {_kind(poll_interval)}"
            )
        answer(self._native.serve_forever, raw)
        return none

    def handle_request(self) -> NoneClass:
        answer(self._native.handle_request)
        return none

    def shutdown(self) -> NoneClass:
        self._native.shutdown()
        return none

    def server_close(self) -> NoneClass:
        self._native.server_close()
        return none

    def server_bind(self) -> NoneClass:
        answer(self._base().server_bind)
        return none

    def server_activate(self) -> NoneClass:
        answer(self._base().server_activate)
        return none

    # --- the hooks a native server calls, which a program overrides ---

    def verify_request(self, request: object, client_address: object) -> Boolean:
        return to_boolean(
            self._base().verify_request(
                _native_request(request, "verify_request"), to_python(client_address)
            )
        )

    def process_request(self, request: object, client_address: object) -> NoneClass:
        answer(
            self._base().process_request,
            _native_request(request, "process_request"),
            to_python(client_address),
        )
        return none

    def finish_request(self, request: object, client_address: object) -> NoneClass:
        answer(
            self._base().finish_request,
            _native_request(request, "finish_request"),
            to_python(client_address),
        )
        return none

    def handle_error(self, request: object, client_address: object) -> NoneClass:
        self._base().handle_error(
            _native_request(request, "handle_error"), to_python(client_address)
        )
        return none

    def shutdown_request(self, request: object) -> NoneClass:
        self._base().shutdown_request(_native_request(request, "shutdown_request"))
        return none

    def close_request(self, request: object) -> NoneClass:
        self._base().close_request(_native_request(request, "close_request"))
        return none

    def handle_timeout(self) -> NoneClass:
        self._base().handle_timeout()
        return none

    def service_actions(self) -> NoneClass:
        self._base().service_actions()
        return none

    def fileno(self) -> Int:
        return Int(self._native.fileno())

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.server_close()

    def __str__(self) -> str:
        address = self._native.server_address
        where = f"{address[0]}:{address[1]}" if isinstance(address, tuple) else address
        return f"<{next(k.__name__ for k in type(self).__mro__ if '_native_class' in vars(k))} {where}>"


class ForkingMixIn(Object, name="ForkingMixIn"):
    """A server that handles each request in a child process, as Python's does.

    A program composes it with a server, `class S(Socketserver.ForkingMixIn,
    Socketserver.TCPServer)`, and the server builds Python's class with
    `socketserver.ForkingMixIn` in front, so each request is handled in a
    child that `fork` starts and that ends when the handler returns.
    `max_children` and `block_on_close` are class attributes of the program's
    subclass.
    """

    __slots__ = ()

    _native_mixin: ClassVar[type] = socketserver.ForkingMixIn


class TCPServer(BaseServer, name="TCPServer"):
    __slots__ = ()
    _native_class = socketserver.TCPServer


class UDPServer(BaseServer, name="UDPServer"):
    __slots__ = ()
    _native_class = socketserver.UDPServer


class ThreadingTCPServer(BaseServer, name="ThreadingTCPServer"):
    __slots__ = ()
    _native_class = socketserver.ThreadingTCPServer


class ThreadingUDPServer(BaseServer, name="ThreadingUDPServer"):
    __slots__ = ()
    _native_class = socketserver.ThreadingUDPServer


class UnixStreamServer(BaseServer, name="UnixStreamServer"):
    __slots__ = ()
    _native_class = socketserver.UnixStreamServer
    _unix = True


class UnixDatagramServer(BaseServer, name="UnixDatagramServer"):
    __slots__ = ()
    _native_class = socketserver.UnixDatagramServer
    _unix = True


class ThreadingUnixStreamServer(BaseServer, name="ThreadingUnixStreamServer"):
    __slots__ = ()
    _native_class = socketserver.ThreadingUnixStreamServer
    _unix = True


class ThreadingUnixDatagramServer(BaseServer, name="ThreadingUnixDatagramServer"):
    __slots__ = ()
    _native_class = socketserver.ThreadingUnixDatagramServer
    _unix = True


class ForkingTCPServer(ForkingMixIn, TCPServer, name="ForkingTCPServer"):
    __slots__ = ()
    _native_class = socketserver.ForkingTCPServer


class ForkingUDPServer(ForkingMixIn, UDPServer, name="ForkingUDPServer"):
    __slots__ = ()
    _native_class = socketserver.ForkingUDPServer


class ForkingUnixStreamServer(
    ForkingMixIn, UnixStreamServer, name="ForkingUnixStreamServer"
):
    __slots__ = ()
    _native_class = socketserver.ForkingUnixStreamServer


class ForkingUnixDatagramServer(
    ForkingMixIn, UnixDatagramServer, name="ForkingUnixDatagramServer"
):
    __slots__ = ()
    _native_class = socketserver.ForkingUnixDatagramServer


@final
class Socketserver(Object, name="Socketserver"):
    """Python's `socketserver`, as a class: `Socketserver.TCPServer(address, Handler)`.

    Every name in Python 3.15's `socketserver.__all__` but `ThreadingMixIn`,
    whose servers are mirrored already composed.
    `tests/test_types/test_socketserver.py` holds the class to it.
    """

    __slots__ = ()

    BaseServer = BaseServer
    TCPServer = TCPServer
    UDPServer = UDPServer
    ThreadingTCPServer = ThreadingTCPServer
    ThreadingUDPServer = ThreadingUDPServer
    UnixStreamServer = UnixStreamServer
    UnixDatagramServer = UnixDatagramServer
    ThreadingUnixStreamServer = ThreadingUnixStreamServer
    ThreadingUnixDatagramServer = ThreadingUnixDatagramServer
    ForkingMixIn = ForkingMixIn
    ForkingTCPServer = ForkingTCPServer
    ForkingUDPServer = ForkingUDPServer
    ForkingUnixStreamServer = ForkingUnixStreamServer
    ForkingUnixDatagramServer = ForkingUnixDatagramServer
    BaseRequestHandler = BaseRequestHandler
    StreamRequestHandler = StreamRequestHandler
    DatagramRequestHandler = DatagramRequestHandler

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Socketserver has no instances — subclass its handler, "
            "as in class Echo(Socketserver.StreamRequestHandler)"
        )
