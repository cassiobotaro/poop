"""`Http.server`: Python's `http.server`, as a class held by `Http`.

Reached as an attribute of `Http`
(`doc/adr/0146-http-server-serves-requests-through-a-program-s-handler-class.md`).
A program subclasses `BaseHTTPRequestHandler`, as in Python, and answers
`do_GET` and its siblings; the server builds one native handler per request
and hands it to a fresh instance of the program's class, which reads the
request off it and writes the response to it.

Both sides are `Socketserver`'s, as Python's are `socketserver`'s: a server is a
`TCPServer` and a handler a `StreamRequestHandler`. The native handler is a
subclass of Python's built once per program class: the attributes Python reads
off the class (`server_version`, `protocol_version`, ...) are copied onto it,
and `do_*` and every message of `_sent` the class overrides are sent to the
program's instance
(`doc/adr/0316-a-request-handler-s-overrides-are-the-ones-the-server-calls.md`).
"""

import http
import http.server
import io
from typing import TYPE_CHECKING, Any, ClassVar, Never, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._filelike import filelike
from poop.types._unequal import overrides
from poop.types._unwrap import _is_absent
from poop.types.file import File
from poop.types.http_message import HTTPMessage
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.socketserver_ import (
    StreamRequestHandler,
    TCPServer,
    Threaded,
    _static,
)
from poop.types.ssl_ import a_file, a_list_of_str, a_password, an_optional_file
from poop.types.string import Str
from poop.types.urllib_request import _a_str, _kind

# circular: http_ imports http_server
lazy from poop.types.http_ import HTTPStatus

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass


def _seen(native: object) -> object:
    """What the native handler sends itself, as the program's override reads it."""
    if isinstance(native, http.HTTPStatus):
        return HTTPStatus(Int(native))
    if isinstance(native, TimeoutError):
        return mirrors.TimeoutError(*native.args)
    if isinstance(native, io.IOBase):
        return File._of(native, binary=True)
    return to_poop(native)


def _answered(value: object) -> object:
    """What the program's override answered, as the native handler reads it."""
    return value._file if isinstance(value, File) else to_python(value)


def _a_code(value: object, selector: str) -> int:
    return an_int(value, selector, "code")


def _text(value: object, name: str) -> str:
    raw = to_python(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{name} must be a str, got {_kind(value)}")


def _a_file(value: object, selector: str, role: str) -> object:
    if isinstance(value, File):
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(f"#{selector}'s {role} must be a file, got {_kind(value)}")


def _a_file_or_none(native: Any) -> File | NoneClass:  # noqa: ANN401 — Python's file or `None`
    return none if native is None else File._of(native, binary=True)


def _optional_str(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else _a_str(value, selector, role)


class BaseHTTPRequestHandler(StreamRequestHandler, name="BaseHTTPRequestHandler"):
    """What a program subclasses to answer requests: `def do_GET(self): ...`."""

    __slots__ = ()

    _native_base = http.server.BaseHTTPRequestHandler
    _settings = (
        *StreamRequestHandler._settings,
        "server_version",
        "sys_version",
        "protocol_version",
        "error_message_format",
        "error_content_type",
        "default_request_version",
        "responses",
    )
    # The messages a native handler sends itself, which a program's class may
    # override; the `do_*` beside them are found on the class.
    _sent: ClassVar[tuple[str, ...]] = (
        "setup",
        "handle",
        "finish",
        "handle_one_request",
        "parse_request",
        "handle_expect_100",
        "send_error",
        "send_response",
        "send_response_only",
        "send_header",
        "end_headers",
        "flush_headers",
        "log_request",
        "log_error",
        "log_message",
        "version_string",
        "date_time_string",
        "log_date_time_string",
        "address_string",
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
    # The short and the long sentence of each code.
    responses: ClassVar[object] = to_poop(
        dict(http.server.BaseHTTPRequestHandler.responses)
    )

    @classmethod
    def _hooks(cls) -> dict[str, object]:
        def sent(name: str) -> Callable[..., object]:
            # Python tells `send_header` an extra header by a private keyword,
            # which a program's override has no way to name.
            def send(self: Any, *args: object, **private: object) -> object:  # noqa: ANN401 — Python's handler
                handler = vars(self)["_poop"]
                if name in cls._sent and not overrides(handler, name):
                    return getattr(cls._native_base, name)(self, *args, **private)
                return _answered(getattr(handler, name)(*map(_seen, args)))

            return send

        # Python looks `do_GET` up on the handler, and answers 501 when absent:
        # each `do_*` the program's class answers is sent to its instance.
        commands = {n for k in cls.__mro__ for n in vars(k) if n.startswith("do_")}
        asked = cls._sent if cls.__module__ == "__main__" else ()
        return {name: sent(name) for name in commands.union(asked)}

    def _python(self, name: str, *args: object) -> Any:  # noqa: ANN401 — the answer is the native's
        """Python's own `name`, which sends the program's overrides from there."""
        return getattr(type(self)._native_base, name)(self._native, *args)

    # --- the request ---

    @property
    def command(self) -> object:
        return to_poop(getattr(self._native, "command", None))

    @command.setter
    def command(self, value: Str) -> None:
        self._native.command = _text(value, "command")

    @property
    def path(self) -> object:
        return to_poop(getattr(self._native, "path", None))

    @path.setter
    def path(self, value: Str) -> None:
        self._native.path = _text(value, "path")

    @property
    def request_version(self) -> object:
        return to_poop(getattr(self._native, "request_version", None))

    @request_version.setter
    def request_version(self, value: Str) -> None:
        self._native.request_version = _text(value, "request_version")

    @property
    def requestline(self) -> object:
        return to_poop(getattr(self._native, "requestline", None))

    @requestline.setter
    def requestline(self, value: Str) -> None:
        self._native.requestline = _text(value, "requestline")

    @property
    def headers(self) -> object:
        headers = getattr(self._native, "headers", None)
        return none if headers is None else HTTPMessage._of(headers)

    @property
    def close_connection(self) -> Boolean:
        return to_poop(bool(self._native.close_connection))

    @close_connection.setter
    def close_connection(self, value: object) -> None:
        self._native.close_connection = bool(to_python(value))

    # --- the steps of a request ---

    def handle(self) -> NoneClass:
        self._python("handle")
        return none

    def handle_one_request(self) -> NoneClass:
        self._python("handle_one_request")
        return none

    def parse_request(self) -> Boolean:
        return to_poop(self._python("parse_request"))

    def handle_expect_100(self) -> Boolean:
        return to_poop(self._python("handle_expect_100"))

    # --- the response ---

    def send_response(self, code: Int, message: object = None) -> NoneClass:
        self._python(
            "send_response",
            _a_code(code, "send_response"),
            _optional_str(message, "send_response", "message"),
        )
        return none

    def send_response_only(self, code: Int, message: object = None) -> NoneClass:
        self._python(
            "send_response_only",
            _a_code(code, "send_response_only"),
            _optional_str(message, "send_response_only", "message"),
        )
        return none

    def send_error(
        self, code: Int, message: object = None, explain: object = None
    ) -> NoneClass:
        self._python(
            "send_error",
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
        self._python("send_header", _a_str(keyword, "send_header", "keyword"), str(raw))
        return none

    def end_headers(self) -> NoneClass:
        self._python("end_headers")
        return none

    def flush_headers(self) -> NoneClass:
        self._python("flush_headers")
        return none

    # --- logging and strings ---

    def log_request(self, code: object = "-", size: object = "-") -> NoneClass:
        self._python("log_request", to_python(code), to_python(size))
        return none

    def log_error(self, format: Str, *args: object) -> NoneClass:  # noqa: A002 — Python's name
        text = _a_str(format, "log_error", "format")
        self._python("log_error", text, *map(to_python, args))
        return none

    def log_message(self, format: Str, *args: object) -> NoneClass:  # noqa: A002 — Python's name
        text = _a_str(format, "log_message", "format")
        self._python("log_message", text, *map(to_python, args))
        return none

    def version_string(self) -> Str:
        return Str(self._python("version_string"))

    def date_time_string(self, timestamp: object = None) -> Str:
        return Str(self._python("date_time_string", to_python(timestamp)))

    def log_date_time_string(self) -> Str:
        return Str(self._python("log_date_time_string"))

    def address_string(self) -> Str:
        return Str(self._python("address_string"))


class SimpleHTTPRequestHandler(BaseHTTPRequestHandler, name="SimpleHTTPRequestHandler"):
    """A handler that serves the files under `directory`, the working one by default."""

    __slots__ = ()

    _native_base = http.server.SimpleHTTPRequestHandler
    _settings = (
        *BaseHTTPRequestHandler._settings,
        "default_content_type",
        "extensions_map",
        "index_pages",
    )
    _sent = (
        *BaseHTTPRequestHandler._sent,
        "send_head",
        "list_directory",
        "translate_path",
        "copyfile",
        "guess_type",
    )

    server_version = Str(http.server.SimpleHTTPRequestHandler.server_version)
    default_content_type: ClassVar[object] = Str(
        http.server.SimpleHTTPRequestHandler.default_content_type
    )
    extensions_map: ClassVar[object] = to_poop(
        http.server.SimpleHTTPRequestHandler.extensions_map
    )
    index_pages: ClassVar[object] = to_poop(
        http.server.SimpleHTTPRequestHandler.index_pages
    )
    directory: ClassVar[object] = none
    extra_response_headers: ClassVar[object] = none

    @classmethod
    def _native_handler(cls) -> type:
        native: Any = super()._native_handler()
        directory = _static(cls, "directory")
        extra = _static(cls, "extra_response_headers")
        if _is_absent(directory) and _is_absent(extra):
            return native
        options: dict[str, object] = {"extra_response_headers": to_python(extra)}
        if not _is_absent(directory):
            options["directory"] = str(to_python(directory))

        def init(self: Any, *args: object) -> None:  # noqa: ANN401 — Python's handler
            native.__init__(self, *args, **options)

        return type(native.__name__, (native,), {"__init__": init})

    def do_GET(self) -> NoneClass:
        self._python("do_GET")
        return none

    def do_HEAD(self) -> NoneClass:
        self._python("do_HEAD")
        return none

    def send_head(self) -> File | NoneClass:
        return _a_file_or_none(self._python("send_head"))

    def list_directory(self, path: Str) -> File | NoneClass:
        listed = self._python("list_directory", _a_str(path, "list_directory", "path"))
        return _a_file_or_none(listed)

    def copyfile(self, source: File, outputfile: File) -> NoneClass:
        self._python(
            "copyfile",
            _a_file(source, "copyfile", "source"),
            _a_file(outputfile, "copyfile", "outputfile"),
        )
        return none

    def translate_path(self, path: Str) -> Str:
        return Str(
            self._python("translate_path", _a_str(path, "translate_path", "path"))
        )

    def guess_type(self, path: Str) -> Str:
        return Str(self._python("guess_type", _a_str(path, "guess_type", "path")))


class HTTPServer(TCPServer, name="HTTPServer"):
    """A server bound to an address: `HTTPServer(("127.0.0.1", 8000), Handler)`."""

    __slots__ = ()

    _native_class = http.server.HTTPServer

    @property
    def server_name(self) -> Str:
        return Str(self._native.server_name)

    @property
    def server_port(self) -> Int:
        return Int(self._native.server_port)


@final
class ThreadingHTTPServer(Threaded, HTTPServer, name="ThreadingHTTPServer"):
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
        self._build(
            server_address,
            RequestHandlerClass,
            bind_and_activate,
            certfile=a_file(certfile, selector, "certfile"),
            keyfile=an_optional_file(keyfile, selector, "keyfile"),
            password=a_password(password, selector),
            alpn_protocols=None
            if _is_absent(alpn_protocols)
            else a_list_of_str(alpn_protocols, selector, "alpn_protocols"),
        )


@final
class ThreadingHTTPSServer(Threaded, HTTPSServer, name="ThreadingHTTPSServer"):
    """An `HTTPSServer` that answers each request in a thread of its own."""

    __slots__ = ()

    _native_class = http.server.ThreadingHTTPSServer


@final
class ServerModule(Object, name="Http.server"):
    """Python's `http.server`, as a class: `Http.server.HTTPServer(address, Handler)`.

    `HTTPSServer` and `ThreadingHTTPSServer` take a certificate file, as
    Python's do (ADR 193).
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
