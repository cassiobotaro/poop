"""`Socketserver`, the injected class that mirrors Python's `socketserver` module.

Built as `Http.server` is
(`doc/adr/0175-socketserver-serves-through-a-program-s-handler-class.md`): a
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

import socket
import socketserver
import sys
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._hooked import crossing
from poop.types._network import a_str_or_bytes, an_address
from poop.types._settings import Setting, written
from poop.types._unequal import overrides
from poop.types._unwrap import _is_absent
from poop.types.boolean import Boolean, to_boolean
from poop.types.bytes import Bytes
from poop.types.file import File
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.socket_ import SocketObject, address, answered, data
from poop.types.traceback_ import report
from poop.types.tuple import Tuple
from poop.types.urllib_request import _kind, answer

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from poop.types.none import NoneClass


def _request(native: object) -> object:
    """A request as a program reads it: a stream's `socket`, a datagram's tuple."""
    if isinstance(native, tuple):
        payload, sock = native
        return Tuple(Bytes(payload), SocketObject._of(sock))
    return SocketObject._of(cast("socket.socket", native))


def _native_request(value: object, selector: str) -> object:
    """The native request behind what `_request` answered, or POOP's refusal."""
    if isinstance(value, SocketObject):
        return value._native
    if isinstance(value, Tuple) and len(value) == 2:
        payload, sock = value
        if isinstance(sock, SocketObject):
            return (data(payload, selector), sock._native)
    raise mirrors.TypeError(
        f"#{selector}'s request must be the one the server handed, got {_kind(value)}"
    )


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

    __slots__ = (
        "__weakref__",
        "_native",
    )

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

    @classmethod
    def _native_handler(cls) -> type:
        """A subclass of Python's handler that hands each request to `cls`."""
        base: Any = cls._native_base

        def init(self: Any, *args: object, **options: object) -> None:  # noqa: ANN401 — Python's handler
            vars(self)["_poop"] = cls._of(self)
            base.__init__(self, *args, **options)

        return type(
            f"_Native{cls.__name__}",
            (base,),
            {"__init__": init, **_settings(cls, cls._settings), **cls._hooks()},
        )

    @classmethod
    def _hooks(cls) -> dict[str, object]:
        """What the native handler sends itself, sent to the program's instance."""

        def sent(step: str) -> Callable[[Any], None]:
            def send(self: Any) -> None:  # noqa: ANN401 — Python's handler
                getattr(vars(self)["_poop"], step)()

            return send

        return {step: sent(step) for step in ("setup", "handle", "finish")}

    @property
    def request(self) -> object:
        return _request(self._native.request)

    @property
    def client_address(self) -> object:
        return address(self._native.client_address)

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
    def connection(self) -> SocketObject:
        return SocketObject._of(self._native.connection)


class DatagramRequestHandler(BaseRequestHandler, name="DatagramRequestHandler"):
    """A handler that reads the datagram from `rfile` and answers it through `wfile`."""

    __slots__ = ()

    _native_base = socketserver.DatagramRequestHandler

    @property
    def packet(self) -> Bytes:
        return Bytes(self._native.packet)

    @property
    def socket(self) -> SocketObject:
        return SocketObject._of(self._native.socket)

    @property
    def rfile(self) -> File:
        return File._of(self._native.rfile, binary=True)

    @property
    def wfile(self) -> File:
        return File._of(self._native.wfile, binary=True)


def _handler_class(value: object, selector: str) -> type:
    if isinstance(value, type) and issubclass(value, BaseRequestHandler):
        return value._native_handler()
    raise mirrors.TypeError(
        f"#{selector}'s RequestHandlerClass must be a subclass of "
        f"BaseRequestHandler, got {_kind(value)}"
    )


# --- servers -------------------------------------------------------------

# What Python keeps on a server's class, and reads off the server.
_SERVER_SETTINGS = (
    "address_family",
    "socket_type",
    "allow_reuse_address",
    "allow_reuse_port",
    "request_queue_size",
    "timeout",
    "max_packet_size",
    "daemon_threads",
    "block_on_close",
    "max_children",
)


_KINDS = {"address_family": socket.AddressFamily, "socket_type": socket.SocketKind}


def _crossing(value: object, name: str) -> object:
    raw = to_python(value)
    if name == "timeout":
        wanted = "an int, a float or none"
        # A `bool` is an `int` to Python, and no number of seconds.
        fits = isinstance(raw, int | float | None) and not isinstance(raw, bool)
    else:
        fits, wanted = isinstance(raw, int), "an int or a bool"
    if not fits:
        raise mirrors.TypeError(f"#{name} must be {wanted}, got {_kind(value)}")
    kind: Any = _KINDS.get(name)
    return kind(raw) if kind and raw in kind else raw


def _settle(cls: type, native_class: type) -> None:
    """Gives `cls` the settings `native_class` has, with Python's defaults."""
    for name in _SERVER_SETTINGS:
        if hasattr(native_class, name):
            default = answered(getattr(native_class, name))
            type.__setattr__(cls, name, Setting(name, _crossing, default, answered))


# What a native server calls on itself that a program's subclass overrides,
# each with the kinds of what it is handed: a request, a client address, or
# nothing (ADR 240).
_HOOKS: dict[str, tuple[str, ...]] = {
    "server_bind": (),
    "server_close": (),
    "server_activate": (),
    "verify_request": ("request", "address"),
    "process_request": ("request", "address"),
    "finish_request": ("request", "address"),
    "handle_error": ("request", "address"),
    "shutdown_request": ("request",),
    "close_request": ("request",),
    "handle_timeout": (),
    "service_actions": (),
    "get_request": (),
    "process_request_thread": ("request", "address"),
}


_RULE = "-" * 40


def _hook(name: str, kinds: tuple[str, ...]) -> Callable[..., object]:
    """A native server's `name`, sent to the program's server with POOP values."""

    def call(self: Any, *args: object) -> object:  # noqa: ANN401 — Python's server
        values = [
            _request(arg) if kind == "request" else address(arg)
            for kind, arg in zip(kinds, args, strict=True)
        ]
        answered = getattr(vars(self)["_poop"], name)(*values)
        if name == "get_request":
            request, client = cast("tuple[object, object]", answered)
            return _native_request(request, name), to_python(client)
        return bool(to_python(answered)) if name == "verify_request" else None

    call.__name__ = name
    return call


def _asking(native_class: type, name: str, hook: Any) -> Callable[..., object]:  # noqa: ANN401 — a method
    """`hook` where the program overrides `name`, and Python's own elsewhere.

    Asked as the message is sent: a program may set the override on the object.
    """
    own: Any = getattr(native_class, name)

    def call(self: Any, *args: object, **kwargs: object) -> object:  # noqa: ANN401 — Python's object
        written = overrides(vars(self).get("_poop"), name)
        return (hook if written else own)(self, *args, **kwargs)

    call.__name__ = name
    return call


def _crossed(hook: Callable[..., object]) -> Callable[..., object]:
    """A hook of `_hooked`'s, on a native server."""

    def call(self: Any, *args: object, **kwargs: object) -> object:  # noqa: ANN401 — Python's server
        return hook(vars(self)["_poop"], *args, **kwargs)

    return call


class Reporting:
    """`handle_error`, with the traceback of the program's own frames."""

    def handle_error(self, request: object, client_address: object) -> None:  # noqa: ARG002 — Python's signature
        exc = sys.exception()
        text = "NoneType: None\n" if exc is None else report(exc)
        sys.stderr.write(
            f"{_RULE}\nException occurred during processing of request from "
            f"{client_address}\n{text}{_RULE}\n"
        )


class BaseServer(Object, name="BaseServer"):
    """What every server answers; a program builds one of its subclasses."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any
    _native_class: ClassVar[type | None] = None
    # What a kind of server is asked beside `_HOOKS`, crossing as it is.
    _asked: ClassVar[Mapping[str, Callable[..., object]]] = {}
    _unix: ClassVar[bool] = False

    def __init_subclass__(cls, **kwargs: Any) -> None:  # noqa: ANN401 — passed through to Object's
        super().__init_subclass__(**kwargs)
        native_class = vars(cls).get("_native_class")
        if native_class is not None:
            _settle(cls, native_class)

    def __init__(
        self,
        server_address: object,
        RequestHandlerClass: object,  # noqa: N803 — Python's name
        bind_and_activate: object = True,
    ) -> None:
        self._build(server_address, RequestHandlerClass, bind_and_activate)

    def _build(
        self,
        server_address: object,
        handler: object,
        bind_and_activate: object,
        **options: object,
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
        # Always a class of the server's own, so a mirror's hook sends the
        # native one past it, as `super()` does, never back to the override.
        reporting: type = type(
            f"_Native{klass.__name__}",
            (Reporting, *mixins, native_class),
            written(klass),
        )
        if klass.__module__ == "__main__":
            hooks = {name: _hook(name, kinds) for name, kinds in _HOOKS.items()} | {
                name: _crossed(hook) for name, hook in klass._asked.items()
            }
            for name, hook in hooks.items():
                if hasattr(reporting, name):
                    setattr(reporting, name, _asking(reporting, name, hook))
        native_class = reporting
        # Bound and activated once the native knows its program's server, so
        # an override of `server_bind` or `server_activate` is the one called,
        # as Python's own `__init__` does it.
        self._native = self._made(
            native_class,
            self._address(server_address, selector),
            self._handler(handler, selector),
            **options,
        )
        vars(self._native)["_poop"] = self
        vars(self._native)["_handler_given"] = handler
        if bool(to_python(bind_and_activate)):
            try:
                answer(self._native.server_bind)
                answer(self._native.server_activate)
            except BaseException:
                self.server_close()
                raise

    def _handler(self, value: object, selector: str) -> type:
        return _handler_class(value, selector)

    def _made(
        self, native_class: type, where: object, handler: type, **options: object
    ) -> Any:  # noqa: ANN401 — Python's server
        """The native server, not bound yet: `_build` binds it, for the overrides."""
        return answer(native_class, where, handler, False, **options)

    def _base(self) -> Any:  # noqa: ANN401 — Python's server
        """The native server seen past the program's overrides, as `super()` sees it."""
        return super(type(self._native), self._native)

    def _address(self, value: object, selector: str) -> object:
        family = written(type(self)).get("address_family")
        if not type(self)._unix and family != socket.AF_UNIX:
            if family == socket.AF_INET6 and isinstance(value, Tuple):
                # Its flow and scope, which may follow the host and the port.
                host = an_address(Tuple(*value._items[:2]), selector, "server_address")
                rest = (an_int(each, selector, "scope") for each in value._items[2:])
                return (*host, *rest)
            return an_address(value, selector, "server_address")
        if isinstance(value, PurePath):
            return str(value)
        return a_str_or_bytes(value, selector, "server_address")

    @property
    def server_address(self) -> object:
        return address(self._native.server_address)

    @property
    def socket(self) -> object:
        return _request(self._native.socket)

    @socket.setter
    def socket(self, value: object) -> None:
        # As `server.socket = context.wrap_socket(server.socket, …)` does it.
        if not isinstance(value, SocketObject):
            raise mirrors.TypeError(f"#socket must be a socket, got {_kind(value)}")
        self._native.socket = value._native

    @property
    def RequestHandlerClass(self) -> object:
        given = vars(self._native)["_handler_given"]
        # `SimpleXMLRPCServer` has one of its own.
        return cast("Any", self)._handler_base if _is_absent(given) else given

    @RequestHandlerClass.setter
    def RequestHandlerClass(self, value: object) -> None:
        native = self._handler(value, "RequestHandlerClass")
        self._native.RequestHandlerClass = native
        vars(self._native)["_handler_given"] = value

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
        self._base().server_close()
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

    def get_request(self) -> Tuple:
        """The next connection, or datagram, and where it came from."""
        request, client = answer(self._base().get_request)
        return Tuple(cast("Object", _request(request)), cast("Object", address(client)))

    def fileno(self) -> Int:
        return Int(self._native.fileno())

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.server_close()

    def __str__(self) -> str:
        address = self._native.server_address
        where = f"{address[0]}:{address[1]}" if isinstance(address, tuple) else address
        return f"<{type(self).__name__} {where}>"


class Threaded(BaseServer, name="BaseServer"):
    """What a server that handles each request in a thread also answers."""

    __slots__ = ()

    def process_request_thread(
        self, request: object, client_address: object
    ) -> NoneClass:
        """What the thread of one request runs."""
        self._base().process_request_thread(
            _native_request(request, "process_request_thread"),
            to_python(client_address),
        )
        return none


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
    _asked: ClassVar[Mapping[str, Callable[..., object]]] = {
        "collect_children": crossing("collect_children")
    }

    def collect_children(self, *, blocking: object = False) -> NoneClass:
        """Wait for the children that have ended, or for every one."""
        server = cast("Any", self)._base()
        server.collect_children(blocking=bool(to_python(blocking)))
        return none


_settle(BaseServer, socketserver.BaseServer)
_settle(ForkingMixIn, socketserver.ForkingMixIn)


class TCPServer(BaseServer, name="TCPServer"):
    __slots__ = ()
    _native_class = socketserver.TCPServer


class UDPServer(TCPServer, name="UDPServer"):
    __slots__ = ()
    _native_class = socketserver.UDPServer


class ThreadingTCPServer(Threaded, TCPServer, name="ThreadingTCPServer"):
    __slots__ = ()
    _native_class = socketserver.ThreadingTCPServer


class ThreadingUDPServer(Threaded, UDPServer, name="ThreadingUDPServer"):
    __slots__ = ()
    _native_class = socketserver.ThreadingUDPServer


class UnixStreamServer(TCPServer, name="UnixStreamServer"):
    __slots__ = ()
    _native_class = socketserver.UnixStreamServer
    _unix = True


class UnixDatagramServer(UDPServer, name="UnixDatagramServer"):
    __slots__ = ()
    _native_class = socketserver.UnixDatagramServer
    _unix = True


class ThreadingUnixStreamServer(
    Threaded, UnixStreamServer, name="ThreadingUnixStreamServer"
):
    __slots__ = ()
    _native_class = socketserver.ThreadingUnixStreamServer
    _unix = True


class ThreadingUnixDatagramServer(
    Threaded, UnixDatagramServer, name="ThreadingUnixDatagramServer"
):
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
