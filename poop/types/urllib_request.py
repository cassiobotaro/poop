"""`Urllib.request`, `Urllib.error` and `Urllib.robotparser`: `urllib` over the network.

Reached as attributes of `Urllib`
(`doc/adr/0139-urllib-request-reaches-the-network-as-python-does.md`), as the
modules are attributes of the package in Python. They reach the network as
Python's do, with nothing in between: the project owner chose network access
without a restriction, as `Path` reaches the disk (ADR 111).

`urlopen` answers a response, an `HTTPResponse` for `http:` and `https:` and
an `addinfourl` for `file:` and `data:`, which reads `bytes`, walks its lines
with every collection message, and is a context manager for `With`. A failure
is raised as the mirror of `urllib.error`'s class: `HTTPError` is also a
response, as in Python, and answers `code`, `reason`, `headers` and `read`.
"""

import http.client
import os
import socket
import ssl
import urllib.error
import urllib.request
import urllib.robotparser
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._conversion import seconds_of
from poop.types._hooked import begun, crossing, hooked, past
from poop.types._iterator_base import _IteratorBase
from poop.types._live import lent, live
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._raw import BUFFERS, Buffer, _faithful
from poop.types._sentinel import MISSING
from poop.types._taken import entered, walked
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.http_errors import client_error
from poop.types.http_message import HTTPMessage
from poop.types.int import Int
from poop.types.list import List
from poop.types.named_tuple import namedtuple
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

# circular: ssl_ reaches _network, which imports this module
lazy from poop.types.ssl_ import a_context, ssl_error

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from poop.types.boolean import Boolean
    from poop.types.dict import Dict
    from poop.types.float import Float
    from poop.types.none import NoneClass


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _a_str(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def _data(value: object, selector: str) -> Buffer | None:
    """A request's body: bytes of any kind, as Python sends it, or none."""
    if _is_absent(value):
        return None
    raw = _faithful(value)
    if isinstance(raw, BUFFERS):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s data must be a bytes-like object or none, got {_kind(value)} — "
        "encode a query first, as in Urllib.parse.urlencode(d).encode()"
    )


def _timeout(value: object, selector: str) -> object:
    if _is_absent(value):
        return cast("Any", socket)._GLOBAL_DEFAULT_TIMEOUT  # urlopen's own default
    raw = seconds_of(value)
    if raw is not MISSING:
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s timeout must be an int, a float or none, got {_kind(value)}"
    )


def _header(value: object, selector: str) -> Any:  # noqa: ANN401 — one of three kinds
    """A header's value: `http.client` writes a `str`, a `bytes` or an `int`."""
    raw = _faithful(value)
    if isinstance(raw, str | bytes | int):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s val must be a str, a bytes or an int, got {_kind(value)}"
    )


def _headers(value: object, selector: str) -> dict[str, Any]:
    if _is_absent(value):
        return {}
    native = entered(value)
    if native is not None and all(
        isinstance(k, str) and isinstance(v, str | bytes | int)
        for k, v in native.items()
    ):
        return cast("dict[str, Any]", native)
    raise mirrors.TypeError(
        f"#{selector}'s headers must be a dict of str to str, bytes or int, got {_kind(value)}"
    )


# --- errors --------------------------------------------------------------


def _attribute(name: str, native: type) -> property:
    """A Python attribute of an error, answered as a POOP value.

    `urllib.error`'s classes set their attributes in `__init__`, so the
    property writes through to the instance's own dict and reads it back,
    falling back to the native class's own property (`HTTPError.reason`).
    """

    def read(self: BaseException) -> object:
        if name in vars(self):
            value = vars(self)[name]
        else:
            value = getattr(native, name).__get__(self)
        if isinstance(value, http.client.HTTPMessage):
            return HTTPMessage._of(value)
        return to_poop(value)

    def write(self: BaseException, value: object) -> None:
        vars(self)[name] = value

    read.__name__ = name
    return property(read, write)


def _crossed(value: object) -> object:
    """What `HTTPError` is built from, as Python's takes it."""
    if isinstance(value, HTTPMessage):
        return value._message
    return value._file if isinstance(value, File) else to_python(value)


def _response_side(native: type) -> dict[str, object]:
    def read(self: urllib.error.HTTPError, amt: object = None) -> Bytes:
        size = an_int(amt, "read", "amt", None)
        fp = self.fp
        return Bytes(b"" if fp is None else cast("Any", fp).read(size))

    def getcode(self: urllib.error.HTTPError) -> Int:
        return Int(self.code)

    def geturl(self: urllib.error.HTTPError) -> Str:
        return Str(self.url)

    def info(self: urllib.error.HTTPError) -> HTTPMessage:
        return HTTPMessage._of(self.hdrs)

    def close(self: urllib.error.HTTPError) -> NoneClass:
        cast("Any", native).close(self)
        return none

    def init(self: urllib.error.HTTPError, *args: object, **kwargs: object) -> None:
        named = {key: _crossed(value) for key, value in kwargs.items()}
        try:
            cast("Any", native).__init__(self, *map(_crossed, args), **named)
        except TypeError as exc:
            reraise_programs_own(exc)
            raise mirrors.TypeError(str(exc)) from None

    return {
        "__init__": init,
        # `HTTP Error 404: Not Found`, as Python words it: the class sets no
        # `args`, so `Exception.__str__` would answer nothing.
        "__str__": native.__str__,
        "code": _attribute("code", native),
        "reason": _attribute("reason", native),
        "headers": _attribute("headers", native),
        "url": _attribute("url", native),
        "read": read,
        "getcode": getcode,
        "geturl": geturl,
        "info": info,
        "close": close,
    }


def _url_error_text(self: BaseException) -> str:
    """Python's sentence, `<urlopen error timed out>`, the reason in POOP's words."""
    return f"<urlopen error {vars(self).get('reason')}>"


URLError = module_mirror(
    urllib.error.URLError,
    "OSError",
    {
        "reason": _attribute("reason", urllib.error.URLError),
        "__str__": _url_error_text,
    },
)
HTTPError = module_mirror(
    urllib.error.HTTPError, URLError, _response_side(urllib.error.HTTPError)
)
ContentTooShortError = module_mirror(
    urllib.error.ContentTooShortError,
    URLError,
    {
        "content": _attribute("content", urllib.error.ContentTooShortError),
        "__str__": _url_error_text,
    },
)


def _mirrored(exc: BaseException) -> BaseException:  # noqa: C901, PLR0911 — one branch per family
    """`exc` as the mirror a program catches, worded as Python words it."""
    if isinstance(exc, urllib.error.HTTPError):
        return HTTPError(exc.url, exc.code, exc.msg, exc.hdrs, exc.fp)
    if isinstance(exc, urllib.error.ContentTooShortError):
        return ContentTooShortError(str(exc.reason), exc.content)
    if isinstance(exc, urllib.error.URLError):
        reason = exc.reason
        if isinstance(reason, BaseException):
            reason = _mirrored(reason)
        return URLError(reason)
    if isinstance(exc, http.client.HTTPException):
        # Before `OSError`: `RemoteDisconnected` is both, and caught as itself.
        return client_error(exc)
    if isinstance(exc, ssl.SSLError):
        # Before `OSError`: `ssl`'s failures are its own mirrors, under `Ssl`.
        return ssl_error(exc)
    if isinstance(exc, TimeoutError):
        return mirrors.TimeoutError(str(exc) or "timed out")
    if isinstance(exc, OSError):
        from poop.types.path_ import answer  # noqa: PLC0415 — circular

        try:
            answer(_reraise, exc)
        except BaseException as mirrored:  # noqa: BLE001 — handed back, not swallowed
            return mirrored
    if isinstance(exc, TypeError):
        return mirrors.TypeError(str(exc))
    if isinstance(exc, ValueError):
        return mirrored_value_error(exc)
    return exc  # pragma: no cover — callers catch only the families above; a URLError's reason is an OSError or a str


def _reraise(exc: BaseException) -> Never:
    raise exc


def answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with a failure on the network raised as its mirror."""
    try:
        return fn(*args, **kwargs)
    except (OSError, http.client.HTTPException, TypeError, ValueError) as exc:
        reraise_programs_own(exc)
        raise _mirrored(exc) from None


# --- responses -----------------------------------------------------------


class _Response(_IteratorBase[Bytes], name="object"):
    """What `urlopen` answers: a file of `bytes` with a status and headers."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            f"{cls.__name__} has no constructor — urlopen answers one, "
            'as in Urllib.request.urlopen("https://example.com")'
        )

    @classmethod
    def _of(cls, native: object) -> _Response:
        response = object.__new__(cls)
        response._native = native
        _IteratorBase.__init__(response, response._lines())
        return response

    def _lines(self) -> Iterator[Bytes]:
        return map(Bytes, iter(lambda: answer(self._native.readline), b""))

    def read(self, amt: object = None) -> Bytes:
        size = an_int(amt, "read", "amt", None)
        return Bytes(answer(self._native.read, size))

    def readline(self, limit: object = None) -> Bytes:
        size = an_int(limit, "readline", "limit", -1)
        return Bytes(answer(self._native.readline, size))

    def readlines(self, hint: object = None) -> List:
        size = an_int(hint, "readlines", "hint", -1)
        return List(*(Bytes(line) for line in answer(self._native.readlines, size)))

    @property
    def status(self) -> object:
        return to_poop(self._native.status)

    @property
    def headers(self) -> HTTPMessage:
        return HTTPMessage._of(self._native.headers)

    @property
    def url(self) -> Str:
        return Str(self._native.url)

    def getcode(self) -> object:
        return to_poop(self._native.getcode())

    def geturl(self) -> Str:
        return Str(self._native.geturl())

    def info(self) -> HTTPMessage:
        return HTTPMessage._of(self._native.info())

    def fileno(self) -> Int:
        return Int(answer(self._native.fileno))

    def close(self) -> NoneClass:
        self._native.close()
        return none

    @property
    def closed(self) -> Boolean:
        return to_boolean(self._native.closed)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self._native.close()


@final
class HTTPResponse(_Response, name="HTTPResponse"):
    """A response over HTTP: `With(Urllib.request.urlopen(url), lambda r: r.read())`."""

    __slots__ = ()

    @property
    def reason(self) -> Str:
        return Str(self._native.reason)

    @property
    def version(self) -> Int:
        return Int(self._native.version)

    @property
    def length(self) -> object:
        return to_poop(self._native.length)

    def getheader(self, name: Str, default: object = None) -> object:
        value = self._native.getheader(_a_str(name, "getheader", "name"))
        if value is None:
            return none if _is_absent(default) else default
        return Str(value)

    def getheaders(self) -> List:
        return List(*(Tuple(Str(k), Str(v)) for k, v in self._native.getheaders()))

    def isclosed(self) -> Boolean:
        return to_boolean(self._native.isclosed())

    def read1(self, n: object = None) -> Bytes:
        size = an_int(n, "read1", "n", -1)
        return Bytes(answer(self._native.read1, size))

    def peek(self, n: object = None) -> Bytes:
        size = an_int(n, "peek", "n", 0)
        return Bytes(answer(self._native.peek, size))


@final
class addinfourl(_Response, name="addinfourl"):  # noqa: N801 — Python's spelling
    """A response from a `file:` or `data:` URL."""

    __slots__ = ()


def _response(native: object) -> _Response:
    if isinstance(native, http.client.HTTPResponse):
        return HTTPResponse._of(native)
    return addinfourl._of(native)


# --- Request -------------------------------------------------------------


# What an opener asks a request as it sends it.
_REQUEST_HOOKS = {
    name: crossing(name)
    for name in (
        "get_method",
        "get_full_url",
        "add_header",
        "add_unredirected_header",
        "has_header",
        "get_header",
        "remove_header",
        "header_items",
        "set_proxy",
        "has_proxy",
    )
}


@final
class Request(Object, name="Request"):
    """A request to open: `Request(url, data=b"...", headers={...}, method="POST")`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: urllib.request.Request

    # Python's constructor assigns these through properties.
    _kept_on_the_object: ClassVar[frozenset[str]] = frozenset({"data", "full_url"})

    def __init__(  # noqa: PLR0913, PLR0917 — Python's own six parameters
        self,
        url: Str,
        data: object = None,
        headers: object = None,
        origin_req_host: object = None,
        unverifiable: object = False,
        method: object = None,
    ) -> None:
        self._native = answer(
            hooked(urllib.request.Request, self, _REQUEST_HOOKS),
            _a_str(url, "Request", "url"),
            _data(data, "Request"),
            _headers(headers, "Request"),
            None
            if _is_absent(origin_req_host)
            else _a_str(origin_req_host, "Request", "origin_req_host"),
            bool(to_python(unverifiable)),
            None if _is_absent(method) else _a_str(method, "Request", "method"),
        )

    @property
    def full_url(self) -> Str:
        return Str(self._native.full_url)

    @full_url.setter
    def full_url(self, value: Str) -> None:
        answer(setattr, self._native, "full_url", _a_str(value, "full_url", "url"))

    @property
    def data(self) -> object:
        return to_poop(self._native.data)

    @data.setter
    def data(self, value: object) -> None:
        self._native.data = _data(value, "data")

    @property
    def method(self) -> object:
        return to_poop(self._native.method)

    @method.setter
    def method(self, value: object) -> None:
        self._native.method = (
            None if _is_absent(value) else _a_str(value, "method", "method")
        )

    @property
    def type(self) -> Str:
        return Str(self._native.type)

    @property
    def host(self) -> Str:
        return Str(self._native.host)

    @property
    def selector(self) -> Str:
        return Str(self._native.selector)

    @property
    def origin_req_host(self) -> Str:
        return Str(self._native.origin_req_host)

    @property
    def unverifiable(self) -> Boolean:
        return to_boolean(self._native.unverifiable)

    @property
    def headers(self) -> Dict:
        return live(self._native.headers)

    @headers.setter
    def headers(self, value: object) -> None:
        _headers(value, "Request")
        self._native.headers = lent(value)

    @property
    def unredirected_hdrs(self) -> Dict:
        return live(self._native.unredirected_hdrs)

    @property
    def timeout(self) -> object:
        return to_poop(getattr(self._native, "timeout", None))

    def get_method(self) -> Str:
        return Str(past(self._native).get_method())

    def get_full_url(self) -> Str:
        return Str(past(self._native).get_full_url())

    def add_header(self, key: Str, val: Str) -> NoneClass:
        past(self._native).add_header(
            _a_str(key, "add_header", "key"), _header(val, "add_header")
        )
        return none

    def add_unredirected_header(self, key: Str, val: Str) -> NoneClass:
        past(self._native).add_unredirected_header(
            _a_str(key, "add_unredirected_header", "key"),
            _header(val, "add_unredirected_header"),
        )
        return none

    def has_header(self, header_name: Str) -> Boolean:
        return to_boolean(
            past(self._native).has_header(
                _a_str(header_name, "has_header", "header_name")
            )
        )

    def get_header(self, header_name: Str, default: object = None) -> object:
        value = past(self._native).get_header(
            _a_str(header_name, "get_header", "header_name")
        )
        if value is None:
            return none if _is_absent(default) else default
        return to_poop(value)

    def remove_header(self, header_name: Str) -> NoneClass:
        past(self._native).remove_header(
            _a_str(header_name, "remove_header", "header_name")
        )
        return none

    def header_items(self) -> List:
        return List(
            *(Tuple(Str(k), to_poop(v)) for k, v in past(self._native).header_items())
        )

    def set_proxy(self, host: Str, type: Str) -> NoneClass:  # noqa: A002 — Python's name
        past(self._native).set_proxy(
            _a_str(host, "set_proxy", "host"), _a_str(type, "set_proxy", "type")
        )
        return none

    def has_proxy(self) -> Boolean:
        return to_boolean(past(self._native).has_proxy())

    def __str__(self) -> str:
        return f"<{type(self).__name__} {self._native.get_method()} {self._native.full_url}>"


def _target(url: object) -> str | urllib.request.Request:
    if isinstance(url, Request):
        return url._native
    raw = _faithful(url)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#urlopen's url must be a str or a Request, got {_kind(url)}"
    )


def _filename(value: object) -> str | None:
    if _is_absent(value):
        return None
    value = pathed(value)
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    from poop.types.path_ import PurePath  # noqa: PLC0415 — circular

    if isinstance(value, PurePath):
        return os.fspath(cast("Any", value))
    raise mirrors.TypeError(
        f"#urlretrieve's filename must be a str or a Path, got {_kind(value)}"
    )


def _hook(value: object) -> Callable[..., object] | None:
    if _is_absent(value):
        return None
    if not callable(value):
        raise mirrors.TypeError(
            f"#urlretrieve's reporthook must be a block, got {_kind(value)}"
        )
    block = value

    def hook(count: int, block_size: int, total: int) -> None:
        block(Int(count), Int(block_size), Int(total))

    return hook


@final
class RequestModule(Object, name="Urllib.request"):
    """Python's `urllib.request`, as a class: `Urllib.request.urlopen(url)`.

    `tests/test_types/test_urllib_request.py` holds it to `__all__`, less the
    opener and handler machinery ADR 139 leaves out.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Urllib.request has no instances — send its functions to it, "
            'as in Urllib.request.urlopen("https://example.com")'
        )

    Request = Request

    @staticmethod
    def urlopen(
        url: Str | Request,
        data: object = None,
        timeout: object = None,
        *,
        context: object = None,
    ) -> _Response:
        return _response(
            answer(
                urllib.request.urlopen,
                _target(url),
                _data(data, "urlopen"),
                _timeout(timeout, "urlopen"),
                context=a_context(context, "urlopen"),
            )
        )

    @staticmethod
    def urlretrieve(
        url: Str,
        filename: object = None,
        reporthook: object = None,
        data: object = None,
    ) -> Tuple:
        path, message = answer(
            urllib.request.urlretrieve,
            _a_str(url, "urlretrieve", "url"),
            _filename(filename),
            _hook(reporthook),
            _data(data, "urlretrieve"),
        )
        return Tuple(Str(path), HTTPMessage._of(message))

    @staticmethod
    def urlcleanup() -> NoneClass:
        urllib.request.urlcleanup()
        return none

    @staticmethod
    def pathname2url(pathname: Str, *, add_scheme: object = False) -> Str:
        return Str(
            urllib.request.pathname2url(
                _a_str(pathname, "pathname2url", "pathname"),
                add_scheme=bool(to_python(add_scheme)),
            )
        )

    @staticmethod
    def url2pathname(
        url: Str, *, require_scheme: object = False, resolve_host: object = False
    ) -> Str:
        return Str(
            answer(
                urllib.request.url2pathname,
                _a_str(url, "url2pathname", "url"),
                require_scheme=bool(to_python(require_scheme)),
                resolve_host=bool(to_python(resolve_host)),
            )
        )

    @staticmethod
    def getproxies() -> Dict:
        return to_poop(dict(urllib.request.getproxies()))


@final
class ErrorModule(Object, name="Urllib.error"):
    """Python's `urllib.error`: `except_(Urllib.error.HTTPError, ...)`."""

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Urllib.error has no instances — catch its classes, "
            "as in Try(...).except_(Urllib.error.HTTPError, lambda e: e.code.print())"
        )

    URLError = URLError
    HTTPError = HTTPError
    ContentTooShortError = ContentTooShortError


# --- robotparser ---------------------------------------------------------

RequestRate = namedtuple(Str("RequestRate"), Str("requests seconds"))


# What the parser asks itself for: making one sets its address, `read` parses
# what it read, `parse` marks when, and each question asks whether it was.
_ROBOT_HOOKS = {
    name: crossing(name) for name in ("modified", "mtime", "parse", "set_url")
}


@final
class RobotFileParser(Object, name="RobotFileParser"):
    """A `robots.txt`: `RobotFileParser(url)`, then `read()` and `can_fetch`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: urllib.robotparser.RobotFileParser

    def __init__(self, url: object = "") -> None:
        address = "" if _is_absent(url) else _a_str(url, "RobotFileParser", "url")
        begun(self, urllib.robotparser.RobotFileParser, _ROBOT_HOOKS)(address)

    @property
    def url(self) -> Str:
        return Str(cast("Any", self._native).url)

    def set_url(self, url: Str) -> NoneClass:
        past(self._native).set_url(_a_str(url, "set_url", "url"))
        return none

    def read(self) -> NoneClass:
        answer(past(self._native).read)
        return none

    def parse(self, lines: object) -> NoneClass:
        native = to_python(lines)
        if isinstance(native, str):
            native = native.splitlines()
        elif (each := walked(lines)) is not None:
            native = [to_python(line) for line in each]
        if not isinstance(native, list) or not all(
            isinstance(line, str) for line in native
        ):
            raise mirrors.TypeError(
                f"#parse expects a str or a list of strs, got {_kind(lines)}"
            )
        past(self._native).parse(native)
        return none

    def can_fetch(self, useragent: Str, url: Str) -> Boolean:
        return to_boolean(
            past(self._native).can_fetch(
                _a_str(useragent, "can_fetch", "useragent"),
                _a_str(url, "can_fetch", "url"),
            )
        )

    def mtime(self) -> Float | Int:
        return cast("Float | Int", to_poop(past(self._native).mtime()))

    def modified(self) -> NoneClass:
        past(self._native).modified()
        return none

    def crawl_delay(self, useragent: Str) -> object:
        return to_poop(
            past(self._native).crawl_delay(
                _a_str(useragent, "crawl_delay", "useragent")
            )
        )

    def request_rate(self, useragent: Str) -> object:
        rate = past(self._native).request_rate(
            _a_str(useragent, "request_rate", "useragent")
        )
        if rate is None:
            return none
        return RequestRate(Int(rate.requests), Int(rate.seconds))

    def site_maps(self) -> object:
        maps = past(self._native).site_maps()
        return none if maps is None else List(*(Str(m) for m in maps))

    def __str__(self) -> str:
        return str(self._native)


@final
class RobotParserModule(Object, name="Urllib.robotparser"):
    """Python's `urllib.robotparser`: `Urllib.robotparser.RobotFileParser(url)`."""

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Urllib.robotparser has no instances — build its parser, "
            'as in Urllib.robotparser.RobotFileParser("https://example.com/robots.txt")'
        )

    RobotFileParser = RobotFileParser
