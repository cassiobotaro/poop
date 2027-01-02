"""`Http.client`: Python's `http.client`, as a class held by `Http`.

Reached as an attribute of `Http`
(`doc/adr/0140-http-is-an-injected-class-holding-client-and-cookies.md`),
as the module is an attribute of the package in Python. A connection reaches
the network as Python's does, with nothing in between (ADR 139).

`getresponse` answers the `HTTPResponse` `Urllib.request.urlopen` answers, and
a failure is raised as the mirror of `http.client`'s class, or of the builtin
an `OSError` mirrors.
"""

import http.client
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_python
from poop.types._filelike import filelike
from poop.types._hooked import past
from poop.types._raw import _faithful
from poop.types._session import a_limit, asking, seconds
from poop.types._settings import Setting, opened
from poop.types._unwrap import _is_absent
from poop.types.file import File
from poop.types.http_errors import CLIENT_ERRORS, HTTPException
from poop.types.http_message import HTTPMessage
from poop.types.http_status import by_status
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.ssl_ import a_context
from poop.types.string import Str
from poop.types.urllib_request import (
    HTTPResponse,
    _a_str,
    _headers,
    _kind,
    _timeout,
    answer,
)

if TYPE_CHECKING:
    from poop.types.bytes import Bytes
    from poop.types.dict import Dict
    from poop.types.none import NoneClass


def _body(value: object, selector: str, role: str) -> str | bytes | None:
    """A body to send: `str`, which Python encodes as ISO-8859-1, `bytes` or none."""
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str, a bytes or none, got {_kind(value)}"
    )


def _header_value(value: object) -> str | bytes | int:
    raw = _faithful(value)
    if isinstance(raw, str | bytes | int) and not isinstance(raw, bool):
        return raw
    raise mirrors.TypeError(
        f"#putheader's value must be a str, a bytes or an int, got {_kind(value)}"
    )


def _bytes(value: object, selector: str, role: str) -> bytes:
    """What goes on the socket as it is: `bytes`, as Python's `send` takes."""
    raw = _faithful(value)
    if isinstance(raw, bytes):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a bytes, got {_kind(value)}")


def _port(value: object, selector: str) -> int | None:
    return an_int(value, selector, "port", None)


def _source(value: object, selector: str) -> tuple[str, int] | None:
    if _is_absent(value):
        return None
    native = to_python(value)
    if (
        isinstance(native, tuple)
        and len(native) == 2
        and isinstance(native[0], str)
        and isinstance(native[1], int)
    ):
        return native
    raise mirrors.TypeError(
        f"#{selector}'s source_address must be a (str, int) tuple or none, "
        f"got {_kind(value)}"
    )


def _flag(value: object) -> bool:
    return bool(to_python(value))


def _a_number(value: object, name: str) -> int:
    return an_int(value, name, "value")


def _a_count(value: object, name: str) -> int | None:
    return an_int(value, name, "value", None)


# What a native connection sends itself, which a program's class may override.
_HOOKS = asking(
    (
        "request",
        "getresponse",
        "set_debuglevel",
        "set_tunnel",
        "get_proxy_response_headers",
        "connect",
        "close",
        "putrequest",
        "putheader",
        "endheaders",
        "send",
    )
)


class HTTPConnection(Object, name="HTTPConnection"):
    """A connection to one host: `Http.client.HTTPConnection("example.com")`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any

    def __init__(  # noqa: PLR0913 — Python's own parameters
        self,
        host: Str,
        port: object = None,
        timeout: object = None,
        source_address: object = None,
        blocksize: object = None,
        *,
        max_response_headers: object = None,
    ) -> None:
        answer(
            opened(self, http.client.HTTPConnection, _HOOKS),
            _a_str(host, "HTTPConnection", "host"),
            _port(port, "HTTPConnection"),
            _timeout(timeout, "HTTPConnection"),
            _source(source_address, "HTTPConnection"),
            an_int(blocksize, "HTTPConnection", "blocksize", 8192),
            max_response_headers=an_int(
                max_response_headers, "HTTPConnection", "max_response_headers", None
            ),
        )

    @property
    def host(self) -> Str:
        return Str(self._native.host)

    @property
    def port(self) -> Int:
        return Int(self._native.port)

    timeout = Setting("timeout", a_limit, read=seconds)
    blocksize = Setting("blocksize", _a_number)
    max_response_headers = Setting("max_response_headers", _a_count)
    debuglevel = Setting("debuglevel", _a_number, Int(0))
    default_port = Setting("default_port", _a_number, Int(http.client.HTTP_PORT))

    def request(
        self,
        method: Str,
        url: Str,
        body: object = None,
        headers: object = None,
        *,
        encode_chunked: object = False,
    ) -> NoneClass:
        answer(
            past(self._native).request,
            _a_str(method, "request", "method"),
            _a_str(url, "request", "url"),
            _body(body, "request", "body"),
            _headers(headers, "request"),
            encode_chunked=_flag(encode_chunked),
        )
        return none

    def getresponse(self) -> HTTPResponse:
        return cast(
            "HTTPResponse", HTTPResponse._of(answer(past(self._native).getresponse))
        )

    def set_debuglevel(self, level: object) -> NoneClass:
        past(self._native).set_debuglevel(an_int(level, "set_debuglevel", "level"))
        return none

    def set_tunnel(
        self, host: Str, port: object = None, headers: object = None
    ) -> NoneClass:
        answer(
            past(self._native).set_tunnel,
            _a_str(host, "set_tunnel", "host"),
            _port(port, "set_tunnel"),
            _headers(headers, "set_tunnel") or None,
        )
        return none

    def get_proxy_response_headers(self) -> object:
        headers = past(self._native).get_proxy_response_headers()
        return none if headers is None else HTTPMessage._of(headers)

    def connect(self) -> NoneClass:
        answer(past(self._native).connect)
        return none

    def close(self) -> NoneClass:
        past(self._native).close()
        return none

    def putrequest(
        self,
        method: Str,
        url: Str,
        skip_host: object = False,
        skip_accept_encoding: object = False,
    ) -> NoneClass:
        answer(
            past(self._native).putrequest,
            _a_str(method, "putrequest", "method"),
            _a_str(url, "putrequest", "url"),
            _flag(skip_host),
            _flag(skip_accept_encoding),
        )
        return none

    def putheader(self, header: Str | Bytes, *values: object) -> NoneClass:
        name = _faithful(header)
        answer(
            past(self._native).putheader,
            name if isinstance(name, bytes) else _a_str(header, "putheader", "header"),
            *(_header_value(v) for v in values),
        )
        return none

    def endheaders(
        self, message_body: object = None, *, encode_chunked: object = False
    ) -> NoneClass:
        answer(
            past(self._native).endheaders,
            None
            if _is_absent(message_body)
            else _bytes(message_body, "endheaders", "message_body"),
            encode_chunked=_flag(encode_chunked),
        )
        return none

    def send(self, data: Bytes) -> NoneClass:
        answer(past(self._native).send, _bytes(data, "send", "data"))
        return none

    def __str__(self) -> str:
        return f"<{type(self).__name__} {self._native.host}:{self._native.port}>"


@final
class HTTPSConnection(HTTPConnection, name="HTTPSConnection"):
    """A connection over TLS, verified with the system's certificates by default."""

    __slots__ = ()

    default_port = Setting("default_port", _a_number, Int(http.client.HTTPS_PORT))

    def __init__(  # noqa: PLR0913 — Python's own parameters
        self,
        host: Str,
        port: object = None,
        *,
        timeout: object = None,
        source_address: object = None,
        context: object = None,
        blocksize: object = None,
        max_response_headers: object = None,
    ) -> None:
        answer(
            opened(self, http.client.HTTPSConnection, _HOOKS),
            _a_str(host, "HTTPSConnection", "host"),
            _port(port, "HTTPSConnection"),
            timeout=_timeout(timeout, "HTTPSConnection"),
            source_address=_source(source_address, "HTTPSConnection"),
            context=a_context(context, "HTTPSConnection"),
            blocksize=an_int(blocksize, "HTTPSConnection", "blocksize", 8192),
            max_response_headers=an_int(
                max_response_headers, "HTTPSConnection", "max_response_headers", None
            ),
        )


@final
class ClientModule(Object, name="Http.client"):
    """Python's `http.client`, as a class: `Http.client.HTTPConnection(host)`.

    `tests/test_types/test_http_client.py` holds it to `__all__`.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Http.client has no instances — send its classes messages, "
            'as in Http.client.HTTPConnection("example.com")'
        )

    HTTPConnection = HTTPConnection
    HTTPSConnection = HTTPSConnection
    HTTPResponse = HTTPResponse
    HTTPMessage = HTTPMessage
    HTTPException = HTTPException
    error = HTTPException
    NotConnected = CLIENT_ERRORS["NotConnected"]
    InvalidURL = CLIENT_ERRORS["InvalidURL"]
    UnknownProtocol = CLIENT_ERRORS["UnknownProtocol"]
    UnknownTransferEncoding = CLIENT_ERRORS["UnknownTransferEncoding"]
    UnimplementedFileMode = CLIENT_ERRORS["UnimplementedFileMode"]
    IncompleteRead = CLIENT_ERRORS["IncompleteRead"]
    ImproperConnectionState = CLIENT_ERRORS["ImproperConnectionState"]
    CannotSendRequest = CLIENT_ERRORS["CannotSendRequest"]
    CannotSendHeader = CLIENT_ERRORS["CannotSendHeader"]
    ResponseNotReady = CLIENT_ERRORS["ResponseNotReady"]
    BadStatusLine = CLIENT_ERRORS["BadStatusLine"]
    LineTooLong = CLIENT_ERRORS["LineTooLong"]
    RemoteDisconnected = CLIENT_ERRORS["RemoteDisconnected"]
    HTTP_PORT = Int(http.client.HTTP_PORT)
    HTTPS_PORT = Int(http.client.HTTPS_PORT)
    responses: Dict = by_status(http.client.responses)

    @staticmethod
    def parse_headers(fp: object) -> HTTPMessage:
        """The headers a file opened as bytes holds, up to the first empty line."""
        held = fp._file if isinstance(fp, File) and fp._binary else filelike(fp)
        if held is None:
            raise mirrors.TypeError(
                f"#parse_headers' fp must be a file opened as bytes, got {_kind(fp)}"
            )
        return HTTPMessage._of(answer(http.client.parse_headers, held))
