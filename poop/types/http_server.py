"""`Http.server`: Python's `http.server`, as a class held by `Http`.

Reached as an attribute of `Http`
(`doc/adr/0200-http-server-serves-requests-through-a-program-s-handler-class.md`).
A program subclasses `BaseHTTPRequestHandler`, as in Python, and answers
`do_GET` and its siblings; the server builds one native handler per request
and hands it to a fresh instance of the program's class, which reads the
request off it and writes the response to it.

The native handler is a subclass of Python's built once per program class:
the attributes Python reads off the class (`server_version`,
`protocol_version`, ...) are copied onto it, and `do_*`, `log_message`,
`log_request` and `log_error` are sent to the program's instance when its
class answers them.
"""

import http.server
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._network import serving, shut_down
from poop.types._unwrap import _is_absent
from poop.types.file import File
from poop.types.http_message import HTTPMessage
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.ssl_ import a_file, a_list_of_str, a_password, an_optional_file
from poop.types.string import Str
from poop.types.tuple import Tuple
from poop.types.urllib_request import _a_str, _kind, answer

if TYPE_CHECKING:
    from poop.types.boolean import Boolean
    from poop.types.float import Float
    from poop.types.none import NoneClass

# What Python reads off a handler's class, and a program's class may set.
_CLASS_SETTINGS = (
    "server_version",
    "sys_version",
    "protocol_version",
    "error_message_format",
    "error_content_type",
    "default_request_version",
)

# What the native handler sends to the program's instance when its class
# answers it: Python calls these on `self`, so an override must be reached.
_Native = http.server.BaseHTTPRequestHandler

_OVERRIDABLE = ("log_message", "log_request", "log_error", "version_string")


def _a_code(value: object, selector: str) -> int:
    return an_int(value, selector, "code")


def _optional_str(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else _a_str(value, selector, role)


class BaseHTTPRequestHandler(Object, name="BaseHTTPRequestHandler"):
    """What a program subclasses to answer requests: `def do_GET(self): ...`."""

    __slots__ = ("_native",)

    _native: Any
    _native_base: ClassVar[type[http.server.BaseHTTPRequestHandler]] = (
        http.server.BaseHTTPRequestHandler
    )

    server_version: ClassVar[object] = Str(
        http.server.BaseHTTPRequestHandler.server_version
    )
    sys_version: ClassVar[object] = Str(http.server.BaseHTTPRequestHandler.sys_version)
    protocol_version: ClassVar[object] = Str(
        http.server.BaseHTTPRequestHandler.protocol_version
    )
    error_message_format: ClassVar[object] = Str(
        http.server.BaseHTTPRequestHandler.error_message_format
    )
    error_content_type: ClassVar[object] = Str(
        http.server.BaseHTTPRequestHandler.error_content_type
    )
    default_request_version: ClassVar[object] = Str(
        http.server.BaseHTTPRequestHandler.default_request_version
    )

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            f"{cls.__name__} has no constructor — a server builds one per request, "
            'as in Http.server.HTTPServer(("127.0.0.1", 8000), MyHandler)'
        )

    @classmethod
    def _of(cls, native: object) -> Self:
        handler = object.__new__(cls)
        handler._native = native
        return handler

    # --- the request ---

    @property
    def command(self) -> object:
        return to_poop(getattr(self._native, "command", None))

    @property
    def path(self) -> object:
        return to_poop(getattr(self._native, "path", None))

    @property
    def request_version(self) -> object:
        return to_poop(getattr(self._native, "request_version", None))

    @property
    def requestline(self) -> object:
        return to_poop(getattr(self._native, "requestline", None))

    @property
    def headers(self) -> object:
        headers = getattr(self._native, "headers", None)
        return none if headers is None else HTTPMessage._of(headers)

    @property
    def client_address(self) -> Tuple:
        host, port = self._native.client_address[:2]
        return Tuple(Str(host), Int(port))

    @property
    def close_connection(self) -> Boolean:
        return to_poop(bool(self._native.close_connection))

    @close_connection.setter
    def close_connection(self, value: object) -> None:
        self._native.close_connection = bool(to_python(value))

    @property
    def rfile(self) -> File:
        return File._of(self._native.rfile, binary=True)

    @property
    def wfile(self) -> File:
        return File._of(self._native.wfile, binary=True)

    # --- the response ---

    def send_response(self, code: Int, message: object = None) -> NoneClass:
        self._native.send_response(
            _a_code(code, "send_response"),
            _optional_str(message, "send_response", "message"),
        )
        return none

    def send_response_only(self, code: Int, message: object = None) -> NoneClass:
        self._native.send_response_only(
            _a_code(code, "send_response_only"),
            _optional_str(message, "send_response_only", "message"),
        )
        return none

    def send_error(
        self, code: Int, message: object = None, explain: object = None
    ) -> NoneClass:
        self._native.send_error(
            _a_code(code, "send_error"),
            _optional_str(message, "send_error", "message"),
            _optional_str(explain, "send_error", "explain"),
        )
        return none

    def send_header(self, keyword: Str, value: object) -> NoneClass:
        raw = to_python(value)
        if not isinstance(raw, str | int) or isinstance(raw, bool):
            raise mirrors.TypeError(
                f"#send_header's value must be a str or an int, got {_kind(value)}"
            )
        self._native.send_header(_a_str(keyword, "send_header", "keyword"), str(raw))
        return none

    def end_headers(self) -> NoneClass:
        self._native.end_headers()
        return none

    def flush_headers(self) -> NoneClass:
        self._native.flush_headers()
        return none

    def handle_expect_100(self) -> object:
        return to_poop(self._native.handle_expect_100())

    # --- logging and strings ---

    def log_request(self, code: object = "-", size: object = "-") -> NoneClass:
        type(self._native).log_request_native(
            self._native, to_python(code), to_python(size)
        )
        return none

    def log_error(self, format: Str, *args: object) -> NoneClass:  # noqa: A002 — Python's name
        type(self._native).log_error_native(
            self._native, _a_str(format, "log_error", "format"), *map(to_python, args)
        )
        return none

    def log_message(self, format: Str, *args: object) -> NoneClass:  # noqa: A002 — Python's name
        type(self._native).log_message_native(
            self._native,
            _a_str(format, "log_message", "format"),
            *map(to_python, args),
        )
        return none

    def version_string(self) -> Str:
        return Str(type(self._native).version_string_native(self._native))

    def date_time_string(self, timestamp: object = None) -> Str:
        raw = to_python(timestamp)
        return Str(self._native.date_time_string(raw))

    def log_date_time_string(self) -> Str:
        return Str(self._native.log_date_time_string())

    def address_string(self) -> Str:
        return Str(self._native.address_string())


class SimpleHTTPRequestHandler(BaseHTTPRequestHandler, name="SimpleHTTPRequestHandler"):
    """A handler that serves the files under `directory`, the working one by default."""

    __slots__ = ()

    _native_base = http.server.SimpleHTTPRequestHandler

    server_version = Str(http.server.SimpleHTTPRequestHandler.server_version)
    directory: ClassVar[object] = none

    def do_GET(self) -> NoneClass:
        http.server.SimpleHTTPRequestHandler.do_GET(self._native)
        return none

    def do_HEAD(self) -> NoneClass:
        http.server.SimpleHTTPRequestHandler.do_HEAD(self._native)
        return none

    def translate_path(self, path: Str) -> Str:
        return Str(self._native.translate_path(_a_str(path, "translate_path", "path")))

    def guess_type(self, path: Str) -> Str:
        return Str(self._native.guess_type(_a_str(path, "guess_type", "path")))


_MISSING = object()


def _static(poop_class: type, name: str) -> object:
    """`name` as the class body set it: a POOP class refuses an instance message."""
    for klass in poop_class.__mro__:
        if name in vars(klass):
            return vars(klass)[name]
    return _MISSING


def _overridden(poop_class: type, name: str) -> bool:
    return _static(poop_class, name) is not vars(BaseHTTPRequestHandler)[name]


def _native_handler(poop_class: type[BaseHTTPRequestHandler]) -> type:
    """A subclass of Python's handler that hands each request to `poop_class`."""
    base: Any = poop_class._native_base
    namespace: dict[str, object] = {}
    for setting in _CLASS_SETTINGS:
        namespace[setting] = str(to_python(_static(poop_class, setting)))
    directory = _static(poop_class, "directory")

    def init(self: _Native, *args: object) -> None:
        vars(self)["_poop"] = poop_class._of(self)
        if (
            base is http.server.SimpleHTTPRequestHandler
            and directory is not _MISSING
            and not _is_absent(directory)
        ):
            base.__init__(self, *args, directory=str(to_python(directory)))
        else:
            base.__init__(self, *args)

    namespace["__init__"] = init
    # Python looks `do_GET` up on the handler, and answers 501 when absent:
    # each `do_*` the program's class answers is sent to its instance.
    for name in {n for k in poop_class.__mro__ for n in vars(k) if n.startswith("do_")}:

        def send(self: _Native, _name: str = name) -> None:
            getattr(vars(self)["_poop"], _name)()

        namespace[name] = send
    for name in _OVERRIDABLE:
        native = getattr(base, name)
        namespace[f"{name}_native"] = native
        if _overridden(poop_class, name):

            def call(self: _Native, *args: object, _name: str = name) -> object:
                answered = getattr(vars(self)["_poop"], _name)(*map(to_poop, args))
                return to_python(answered)

            namespace[name] = call
    return type(f"_Native{poop_class.__name__}", (base,), namespace)


def _handler_class(value: object, selector: str) -> type:
    if isinstance(value, type) and issubclass(value, BaseHTTPRequestHandler):
        return _native_handler(value)
    raise mirrors.TypeError(
        f"#{selector}'s RequestHandlerClass must be a subclass of "
        f"BaseHTTPRequestHandler, got {_kind(value)}"
    )


def _address(value: object, selector: str) -> tuple[str, int]:
    native = to_python(value)
    if (
        isinstance(native, tuple)
        and len(native) == 2
        and isinstance(native[0], str)
        and isinstance(native[1], int)
    ):
        return native
    raise mirrors.TypeError(
        f"#{selector}'s server_address must be a (str, int) tuple, got {_kind(value)}"
    )


class HTTPServer(Object, name="HTTPServer"):
    """A server bound to an address: `HTTPServer(("127.0.0.1", 8000), Handler)`."""

    __slots__ = ("_native",)

    _native: Any
    _native_class: ClassVar[type] = http.server.HTTPServer

    def __init__(
        self,
        server_address: object,
        RequestHandlerClass: object,  # noqa: N803 — Python's name
        bind_and_activate: object = True,
    ) -> None:
        selector = type(self).__name__
        self._native = answer(
            type(self)._native_class,
            _address(server_address, selector),
            _handler_class(RequestHandlerClass, selector),
            bool(to_python(bind_and_activate)),
        )

    @property
    def server_address(self) -> Tuple:
        host, port = self._native.server_address[:2]
        return Tuple(Str(host), Int(port))

    @property
    def server_name(self) -> Str:
        return Str(self._native.server_name)

    @property
    def server_port(self) -> Int:
        return Int(self._native.server_port)

    @property
    def timeout(self) -> object:
        return to_poop(self._native.timeout)

    @timeout.setter
    def timeout(self, value: Float | Int | NoneClass) -> None:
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
                f"#serve_forever's poll_interval must be an int or a float, "
                f"got {_kind(poll_interval)}"
            )
        with serving(self._native):
            answer(self._native.serve_forever, raw)
        return none

    def handle_request(self) -> NoneClass:
        answer(self._native.handle_request)
        return none

    def shutdown(self) -> NoneClass:
        shut_down(self._native)
        return none

    def server_close(self) -> NoneClass:
        self._native.server_close()
        return none

    def server_bind(self) -> NoneClass:
        answer(self._native.server_bind)
        return none

    def server_activate(self) -> NoneClass:
        answer(self._native.server_activate)
        return none

    def fileno(self) -> Int:
        return Int(self._native.fileno())

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self._native.server_close()

    def __str__(self) -> str:
        host, port = self._native.server_address[:2]
        return f"<{type(self).__name__} {host}:{port}>"


@final
class ThreadingHTTPServer(HTTPServer, name="ThreadingHTTPServer"):
    """A server that answers each request in a thread of its own."""

    __slots__ = ()

    _native_class = http.server.ThreadingHTTPServer


class HTTPSServer(HTTPServer, name="HTTPSServer"):
    """A server over TLS, with the certificate it presents.

    `HTTPSServer(("127.0.0.1", 8443), Handler, certfile="cert.pem")`. Python's
    builds its own context from `certfile`, `keyfile` and `password`; there
    is no `context` to hand it.
    """

    __slots__ = ()

    _native_class = http.server.HTTPSServer

    def __init__(  # noqa: PLR0913 — Python's own parameters
        self,
        server_address: object,
        RequestHandlerClass: object,  # noqa: N803 — Python's name
        bind_and_activate: object = True,
        *,
        certfile: object = None,
        keyfile: object = None,
        password: object = None,
        alpn_protocols: object = None,
    ) -> None:
        selector = type(self).__name__
        if _is_absent(certfile):
            raise mirrors.TypeError(
                f"#{selector}'s certfile is required — the certificate the "
                f"server presents, as in Http.server.{selector}(address, Handler, "
                'certfile="cert.pem")'
            )
        self._native = answer(
            type(self)._native_class,
            _address(server_address, selector),
            _handler_class(RequestHandlerClass, selector),
            bool(to_python(bind_and_activate)),
            certfile=a_file(certfile, selector, "certfile"),
            keyfile=an_optional_file(keyfile, selector, "keyfile"),
            password=a_password(password, selector),
            alpn_protocols=None
            if _is_absent(alpn_protocols)
            else a_list_of_str(alpn_protocols, selector, "alpn_protocols"),
        )


@final
class ThreadingHTTPSServer(HTTPSServer, name="ThreadingHTTPSServer"):
    """An `HTTPSServer` that answers each request in a thread of its own."""

    __slots__ = ()

    _native_class = http.server.ThreadingHTTPSServer


@final
class ServerModule(Object, name="Http.server"):
    """Python's `http.server`, as a class: `Http.server.HTTPServer(address, Handler)`.

    `HTTPSServer` and `ThreadingHTTPSServer` take a certificate file, as
    Python's do (ADR 276).
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Http.server has no instances — subclass its handler, "
            "as in class Hello(Http.server.BaseHTTPRequestHandler)"
        )

    HTTPServer = HTTPServer
    ThreadingHTTPServer = ThreadingHTTPServer
    HTTPSServer = HTTPSServer
    ThreadingHTTPSServer = ThreadingHTTPSServer
    BaseHTTPRequestHandler = BaseHTTPRequestHandler
    SimpleHTTPRequestHandler = SimpleHTTPRequestHandler
