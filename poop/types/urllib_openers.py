"""The openers of `urllib.request`: handlers, password managers and `Urllib.request`.

An opener asks its handlers, in the order each says, to change a request, to
open it, to look at the response and to deal with an error. Python's opener and
handlers do the work, and send a program's object what its class overrides
(`doc/adr/0364-urllib-request-holds-openers-a-program-extends.md`).
"""

import re
import urllib.request
from typing import TYPE_CHECKING, Any, ClassVar, Never, cast, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._live import lent, live
from poop.types._sentinel import MISSING
from poop.types._settings import Setting
from poop.types._taken import entered, walked
from poop.types._unwrap import _is_absent
from poop.types.http_client import HTTPConnection
from poop.types.http_cookiejar import a_jar
from poop.types.http_message import HTTPMessage
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple
from poop.types.urllib_crossing import (
    Crossed,
    _programs,
    a_flag,
    a_request,
    a_response,
    headers,
    native,
    seen,
)
from poop.types.urllib_request import (
    Request,
    _a_str,
    _data,
    _filename,
    _hook,
    _kind,
    _Response,
    _target,
    _timeout,
    answer,
)

# circular: ssl_ reaches _network, which urllib_request is behind
lazy from poop.types.ssl_ import a_context

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.dict import Dict
    from poop.types.none import NoneClass


def _as_python(value: object, _name: str) -> object:
    return to_python(value)


def _constant(native_class: type, name: str) -> Setting:
    return Setting(name, _as_python, to_poop(getattr(native_class, name)))


# --- handlers -----------------------------------------------------------------

# What an opener asks a handler for, by the scheme of the address:
# `https_open`, `ftp_request`, `http_error_404`.
_PROTOCOL = re.compile(r"[a-z][a-z0-9+.-]*_(open|request|response|error(_\w+)?)")


class _Handler(Crossed, name="object"):
    """What the handlers share with the authentication Python writes apart."""

    __slots__ = ()

    _ASKED: ClassVar[Callable[[str], object]] = staticmethod(_PROTOCOL.fullmatch)

    def _asks_its_opener(self, name: str, *args: object) -> Any:  # noqa: ANN401 — a response, or none
        """`_ask` for a message that opens another request."""
        if not hasattr(self._native, "parent"):
            raise mirrors.AttributeError(
                f"{type(self).__name__} is in no opener — "
                "as in Urllib.request.build_opener(handler)"
            )
        return self._ask(name, *args)

    def _failed(self, name: str, *sent: object) -> Any:  # noqa: ANN401 — a response, or none
        """What an error handler answers: Python hands it these five each time."""
        req, fp, code, msg, hdrs = sent
        return self._asks_its_opener(
            name,
            a_request(req, name),
            a_response(fp, name, "fp"),
            an_int(code, name, "code"),
            _a_str(msg, name, "msg"),
            headers(hdrs, name),
        )


class BaseHandler(_Handler, name="BaseHandler"):
    """What every handler extends.

    A program's answers `http_request`, `http_open`, `http_response` or
    `http_error_404`, and those of any other scheme, `foo_open`.
    """

    __slots__ = ()

    _NATIVE = urllib.request.BaseHandler

    handler_order = _constant(_NATIVE, "handler_order")

    @property
    def parent(self) -> object:
        """The opener the handler is in."""
        if not hasattr(self._native, "parent"):
            raise mirrors.AttributeError("parent")
        return seen(self._native.parent)

    @parent.setter
    def parent(self, opener: object) -> None:
        self._native.parent = native(opener)

    def add_parent(self, parent: object) -> NoneClass:
        if not isinstance(parent, OpenerDirector) and not _programs(parent):
            raise mirrors.TypeError(
                f"#add_parent expects an OpenerDirector, got {_kind(parent)}"
            )
        return self._ask("add_parent", native(parent))

    def close(self) -> NoneClass:
        return self._ask("close")

    def __lt__(self, other: object) -> Boolean:
        if not isinstance(other, BaseHandler):
            return NotImplemented
        return self._ask("__lt__", other._native)


class HTTPErrorProcessor(BaseHandler, name="HTTPErrorProcessor"):
    """Hands every response that is no success to the error handlers."""

    __slots__ = ()

    _NATIVE = urllib.request.HTTPErrorProcessor

    handler_order = _constant(_NATIVE, "handler_order")

    def http_response(self, request: object, response: object) -> object:
        return self._asks_its_opener(
            "http_response",
            a_request(request, "http_response", "request"),
            a_response(response, "http_response"),
        )

    https_response = http_response


class HTTPDefaultErrorHandler(BaseHandler, name="HTTPDefaultErrorHandler"):
    """Raises `HTTPError` for the errors no other handler dealt with."""

    __slots__ = ()

    _NATIVE = urllib.request.HTTPDefaultErrorHandler

    def http_error_default(
        self, req: object, fp: object, code: object, msg: Str, hdrs: object
    ) -> object:
        name = "http_error_default"
        return self._ask(
            name,
            a_request(req, name),
            native(fp),
            an_int(code, name, "code"),
            _a_str(msg, name, "msg"),
            headers(hdrs, name, "hdrs"),
        )


class HTTPRedirectHandler(BaseHandler, name="HTTPRedirectHandler"):
    """Follows a redirection, as `redirect_request` says."""

    __slots__ = ()

    _NATIVE = urllib.request.HTTPRedirectHandler

    max_repeats = _constant(_NATIVE, "max_repeats")
    max_redirections = _constant(_NATIVE, "max_redirections")
    inf_msg = _constant(_NATIVE, "inf_msg")

    def redirect_request(  # noqa: PLR0913, PLR0917 — Python's signature
        self,
        req: object,
        fp: object,
        code: object,
        msg: Str,
        headers: object,
        newurl: Str,
    ) -> Request | NoneClass:
        """The request that follows, or none for another handler to try."""
        name = "redirect_request"
        return self._ask(
            name,
            a_request(req, name),
            native(fp),
            an_int(code, name, "code"),
            _a_str(msg, name, "msg"),
            native(headers),
            _a_str(newurl, name, "newurl"),
        )

    def http_error_302(
        self, req: object, fp: object, code: object, msg: Str, headers: object
    ) -> object:
        return self._failed("http_error_302", req, fp, code, msg, headers)

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


class ProxyHandler(BaseHandler, name="ProxyHandler"):
    """Sends each request through the proxy of its scheme.

    With none given, the environment names them; `ProxyHandler({})` uses none.
    """

    __slots__ = ()

    _NATIVE = urllib.request.ProxyHandler

    handler_order = _constant(_NATIVE, "handler_order")

    def __init__(self, proxies: object = None) -> None:
        self._begin(None if _is_absent(proxies) else _proxies(proxies))

    @property
    def proxies(self) -> Dict:
        return live(self._native.proxies)

    @proxies.setter
    def proxies(self, proxies: object) -> None:
        self._native.proxies = _proxies(proxies)

    def proxy_open(self, req: object, proxy: Str, type: Str) -> object:  # noqa: A002 — Python's name
        return self._asks_its_opener(
            "proxy_open",
            a_request(req, "proxy_open"),
            _a_str(proxy, "proxy_open", "proxy"),
            _a_str(type, "proxy_open", "type"),
        )


def _proxies(value: object) -> dict[str, str]:
    held = entered(value)
    if held is None or not all(
        isinstance(name, str) and isinstance(url, str) for name, url in held.items()
    ):
        raise mirrors.TypeError(
            f"#ProxyHandler's proxies must be a dict of str to str, got {_kind(value)}"
        )
    return dict(held)


class HTTPCookieProcessor(BaseHandler, name="HTTPCookieProcessor"):
    """Keeps the cookies of each response in a jar, and sends them back."""

    __slots__ = ()

    _NATIVE = urllib.request.HTTPCookieProcessor

    def __init__(self, cookiejar: object = None) -> None:
        self._begin(
            None if _is_absent(cookiejar) else a_jar(cookiejar, "HTTPCookieProcessor")
        )

    @property
    def cookiejar(self) -> object:
        return seen(self._native.cookiejar)

    @cookiejar.setter
    def cookiejar(self, jar: object) -> None:
        self._native.cookiejar = a_jar(jar, "cookiejar")

    def http_request(self, request: object) -> object:
        return self._ask("http_request", a_request(request, "http_request", "request"))

    def http_response(self, request: object, response: object) -> object:
        return self._ask(
            "http_response",
            a_request(request, "http_response", "request"),
            a_response(response, "http_response"),
        )

    https_request = http_request
    https_response = http_response


# --- passwords ----------------------------------------------------------------


def _realm(value: object, selector: str) -> str | None:
    return None if _is_absent(value) else _a_str(value, selector, "realm")


def _addresses(value: object, selector: str) -> str | list[str]:
    raw = to_python(value)
    if isinstance(raw, str):
        return raw
    if (each := walked(value)) is None:
        raise mirrors.TypeError(
            f"#{selector}'s uri must be a str or a collection of str, "
            f"got {_kind(value)}"
        )
    return [_a_str(uri, selector, "uri") for uri in each]


def _reduced(value: object, role: str) -> tuple[Any, ...]:
    raw = to_python(value)
    if isinstance(raw, tuple) and len(raw) == 2:
        return raw
    raise mirrors.TypeError(
        f"#is_suburi's {role} must be what #reduce_uri answers, got {_kind(value)}"
    )


class HTTPPasswordMgr(Crossed, name="HTTPPasswordMgr"):
    """The user and password of each realm and address."""

    __slots__ = ()

    _NATIVE = urllib.request.HTTPPasswordMgr

    def __init__(self) -> None:
        self._begin()

    @property
    def passwd(self) -> Dict:
        return seen(self._native.passwd)

    def add_password(
        self, realm: object, uri: object, user: Str, passwd: Str
    ) -> NoneClass:
        return self._ask("add_password", *_password(realm, uri, user, passwd))

    def find_user_password(self, realm: object, authuri: Str) -> Tuple:
        """The user and the password, or two nones."""
        return self._ask(
            "find_user_password",
            _realm(realm, "find_user_password"),
            _a_str(authuri, "find_user_password", "authuri"),
        )

    def reduce_uri(self, uri: Str, default_port: object = True) -> Tuple:
        """The authority and the path of an address."""
        return self._ask(
            "reduce_uri",
            _a_str(uri, "reduce_uri", "uri"),
            a_flag(default_port, "reduce_uri", "default_port", default=True),
        )

    def is_suburi(self, base: Tuple, test: Tuple) -> Boolean:
        """Whether `test` is below `base`, each reduced."""
        return self._ask("is_suburi", _reduced(base, "base"), _reduced(test, "test"))


def _password(
    realm: object, uri: object, user: object, passwd: object
) -> tuple[object, ...]:
    return (
        _realm(realm, "add_password"),
        _addresses(uri, "add_password"),
        _a_str(user, "add_password", "user"),
        _a_str(passwd, "add_password", "passwd"),
    )


class HTTPPasswordMgrWithDefaultRealm(
    HTTPPasswordMgr, name="HTTPPasswordMgrWithDefaultRealm"
):
    """Answers the password of the realm none for a realm it does not know."""

    __slots__ = ()

    _NATIVE = urllib.request.HTTPPasswordMgrWithDefaultRealm


class HTTPPasswordMgrWithPriorAuth(
    HTTPPasswordMgrWithDefaultRealm, name="HTTPPasswordMgrWithPriorAuth"
):
    """Remembers where a password was taken, to send it before it is asked for."""

    __slots__ = ()

    _NATIVE = urllib.request.HTTPPasswordMgrWithPriorAuth

    @property
    def authenticated(self) -> Dict:
        return seen(self._native.authenticated)

    def add_password(
        self,
        realm: object,
        uri: object,
        user: Str,
        passwd: Str,
        is_authenticated: object = False,
    ) -> NoneClass:
        return self._ask(
            "add_password",
            *_password(realm, uri, user, passwd),
            a_flag(is_authenticated, "add_password", "is_authenticated"),
        )

    def update_authenticated(
        self, uri: object, is_authenticated: object = False
    ) -> NoneClass:
        return self._ask(
            "update_authenticated",
            _addresses(uri, "update_authenticated"),
            a_flag(is_authenticated, "update_authenticated", "is_authenticated"),
        )

    def is_authenticated(self, authuri: Str) -> object:
        """Whether a password was taken there, or none where none was added."""
        return self._ask(
            "is_authenticated", _a_str(authuri, "is_authenticated", "authuri")
        )


def _a_manager(value: object, selector: str) -> object:
    if _is_absent(value):
        return None
    if isinstance(value, HTTPPasswordMgr) or _programs(value):
        return native(value)
    raise mirrors.TypeError(
        f"#{selector}'s password manager must be an HTTPPasswordMgr, got {_kind(value)}"
    )


class _Authenticating(_Handler, name="object"):
    """What the basic and the digest authentication share."""

    __slots__ = ()

    @property
    def passwd(self) -> object:
        """The password manager."""
        return seen(self._native.passwd)

    @passwd.setter
    def passwd(self, manager: object) -> None:
        self._native.passwd = _a_manager(manager, "passwd")

    def add_password(
        self,
        realm: object,
        uri: object,
        user: Str,
        passwd: Str,
        is_authenticated: object = MISSING,
    ) -> NoneClass:
        """`add_password`, sent to the manager.

        `is_authenticated` is for one that keeps it, as
        `HTTPPasswordMgrWithPriorAuth` does.
        """
        manager = cast("Any", self.passwd)
        if is_authenticated is MISSING:
            return manager.add_password(realm, uri, user, passwd)
        if type(manager) in (HTTPPasswordMgr, HTTPPasswordMgrWithDefaultRealm):
            raise mirrors.TypeError(
                "#add_password takes is_authenticated for an "
                "HTTPPasswordMgrWithPriorAuth, and this handler's manager is "
                f"{_kind(manager)}"
            )
        return manager.add_password(realm, uri, user, passwd, is_authenticated)


class AbstractBasicAuthHandler(_Authenticating, name="AbstractBasicAuthHandler"):
    """Basic authentication, for a handler that says when it is asked for."""

    __slots__ = ()

    _NATIVE = urllib.request.AbstractBasicAuthHandler

    def __init__(self, password_mgr: object = None) -> None:
        self._begin(_a_manager(password_mgr, type(self).__name__))

    def http_error_auth_reqed(
        self, authreq: Str, host: Str, req: object, headers: object
    ) -> object:
        return self._asks_its_opener(
            "http_error_auth_reqed", *_challenged(authreq, host, req, headers)
        )

    def retry_http_basic_auth(self, host: Str, req: object, realm: Str) -> object:
        name = "retry_http_basic_auth"
        return self._asks_its_opener(
            name, _a_str(host, name, "host"), a_request(req, name), _realm(realm, name)
        )

    def http_request(self, req: object) -> object:
        return self._ask("http_request", a_request(req, "http_request"))

    def http_response(self, req: object, response: object) -> object:
        return self._ask(
            "http_response",
            a_request(req, "http_response"),
            a_response(response, "http_response"),
        )

    https_request = http_request
    https_response = http_response


def _challenged(
    header: object, host: object, req: object, hdrs: object
) -> tuple[object, ...]:
    name = "http_error_auth_reqed"
    return (
        _a_str(header, name, "authreq"),
        _a_str(host, name, "host"),
        a_request(req, name),
        headers(hdrs, name),
    )


class HTTPBasicAuthHandler(
    AbstractBasicAuthHandler, BaseHandler, name="HTTPBasicAuthHandler"
):
    """Answers a server that asks for a password."""

    __slots__ = ()

    _NATIVE = urllib.request.HTTPBasicAuthHandler

    auth_header = _constant(_NATIVE, "auth_header")

    def http_error_401(
        self, req: object, fp: object, code: object, msg: Str, headers: object
    ) -> object:
        return self._failed("http_error_401", req, fp, code, msg, headers)


class ProxyBasicAuthHandler(
    AbstractBasicAuthHandler, BaseHandler, name="ProxyBasicAuthHandler"
):
    """Answers a proxy that asks for a password."""

    __slots__ = ()

    _NATIVE = urllib.request.ProxyBasicAuthHandler

    auth_header = _constant(_NATIVE, "auth_header")

    def http_error_407(
        self, req: object, fp: object, code: object, msg: Str, headers: object
    ) -> object:
        return self._failed("http_error_407", req, fp, code, msg, headers)


class AbstractDigestAuthHandler(_Authenticating, name="AbstractDigestAuthHandler"):
    """Digest authentication, for a handler that says when it is asked for."""

    __slots__ = ()

    _NATIVE = urllib.request.AbstractDigestAuthHandler

    def __init__(self, passwd: object = None) -> None:
        self._begin(_a_manager(passwd, type(self).__name__))

    retried = Setting("retried", _as_python)
    nonce_count = Setting("nonce_count", _as_python)
    last_nonce = Setting("last_nonce", _as_python)

    def reset_retry_count(self) -> NoneClass:
        return self._ask("reset_retry_count")

    def http_error_auth_reqed(
        self, auth_header: Str, host: Str, req: object, headers: object
    ) -> object:
        return self._asks_its_opener(
            "http_error_auth_reqed", *_challenged(auth_header, host, req, headers)
        )

    def retry_http_digest_auth(self, req: object, auth: Str) -> object:
        name = "retry_http_digest_auth"
        return self._asks_its_opener(
            name, a_request(req, name), _a_str(auth, name, "auth")
        )

    def get_cnonce(self, nonce: Str) -> Str:
        return self._ask("get_cnonce", _a_str(nonce, "get_cnonce", "nonce"))

    def get_authorization(self, req: object, chal: object) -> object:
        challenge = entered(chal)
        if challenge is None:
            raise mirrors.TypeError(
                f"#get_authorization's chal must be a dict, got {_kind(chal)}"
            )
        return self._ask(
            "get_authorization", a_request(req, "get_authorization"), challenge
        )


class HTTPDigestAuthHandler(
    BaseHandler, AbstractDigestAuthHandler, name="HTTPDigestAuthHandler"
):
    """Answers a server that asks for a digest of the password."""

    __slots__ = ()

    _NATIVE = urllib.request.HTTPDigestAuthHandler

    auth_header = _constant(_NATIVE, "auth_header")
    handler_order = _constant(_NATIVE, "handler_order")

    def http_error_401(
        self, req: object, fp: object, code: object, msg: Str, headers: object
    ) -> object:
        return self._failed("http_error_401", req, fp, code, msg, headers)


class ProxyDigestAuthHandler(
    BaseHandler, AbstractDigestAuthHandler, name="ProxyDigestAuthHandler"
):
    """Answers a proxy that asks for a digest of the password."""

    __slots__ = ()

    _NATIVE = urllib.request.ProxyDigestAuthHandler

    auth_header = _constant(_NATIVE, "auth_header")
    handler_order = _constant(_NATIVE, "handler_order")

    def http_error_407(
        self, req: object, fp: object, code: object, msg: Str, headers: object
    ) -> object:
        return self._failed("http_error_407", req, fp, code, msg, headers)


# --- what opens an address ----------------------------------------------------


def _connecting(http_class: object) -> Callable[..., object]:
    """`http_class`, a connection of `Http.client`'s, as Python builds one."""
    if not isinstance(http_class, type) or not issubclass(http_class, HTTPConnection):
        raise mirrors.TypeError(
            "#do_open's http_class must be a class of connection, "
            f"got {_kind(http_class)} — as in Http.client.HTTPConnection"
        )

    def connect(host: str, **kwargs: Any) -> object:  # noqa: ANN401 — the connection's own arguments
        named = {name: seen(value) for name, value in kwargs.items()}
        return http_class(Str(host), **named)._native

    return connect


class _Connecting(BaseHandler, name="AbstractHTTPHandler"):
    """What opens `http:` and `https:` over a connection."""

    __slots__ = ()

    def set_http_debuglevel(self, level: object) -> NoneClass:
        return self._ask(
            "set_http_debuglevel", an_int(level, "set_http_debuglevel", "level")
        )

    def do_open(
        self, http_class: object, req: object, **http_conn_args: object
    ) -> object:
        """Send `req` over a connection of the class given, and answer the response."""
        return self._ask(
            "do_open",
            _connecting(http_class),
            a_request(req, "do_open"),
            **http_conn_args,
        )

    def do_request_(self, request: object) -> object:
        """The request, with the headers every one needs."""
        return self._asks_its_opener(
            "do_request_", a_request(request, "do_request_", "request")
        )


class HTTPHandler(_Connecting, name="HTTPHandler"):
    """Opens `http:`."""

    __slots__ = ()

    _NATIVE = urllib.request.HTTPHandler

    def __init__(self, debuglevel: object = None) -> None:
        self._begin(an_int(debuglevel, "HTTPHandler", "debuglevel", None))

    def http_open(self, req: object) -> object:
        return self._ask("http_open", a_request(req, "http_open"))

    def http_request(self, request: object) -> object:
        return self.do_request_(request)


class HTTPSHandler(_Connecting, name="HTTPSHandler"):
    """Opens `https:`, with the context given."""

    __slots__ = ()

    _NATIVE = urllib.request.HTTPSHandler

    def __init__(
        self,
        debuglevel: object = None,
        context: object = None,
        check_hostname: object = None,
    ) -> None:
        self._begin(
            an_int(debuglevel, "HTTPSHandler", "debuglevel", None),
            a_context(context, "HTTPSHandler"),
            None
            if _is_absent(check_hostname)
            else a_flag(check_hostname, "HTTPSHandler", "check_hostname"),
        )

    def https_open(self, req: object) -> object:
        return self._ask("https_open", a_request(req, "https_open"))

    def https_request(self, request: object) -> object:
        return self.do_request_(request)


class FileHandler(BaseHandler, name="FileHandler"):
    """Opens `file:`."""

    __slots__ = ()

    _NATIVE = urllib.request.FileHandler

    def file_open(self, req: object) -> object:
        return self._ask("file_open", a_request(req, "file_open"))

    def open_local_file(self, req: object) -> object:
        return self._ask("open_local_file", a_request(req, "open_local_file"))

    def get_names(self) -> Tuple:
        """The addresses that are this machine's."""
        return self._ask("get_names")


class FTPHandler(BaseHandler, name="FTPHandler"):
    """Opens `ftp:`."""

    __slots__ = ()

    _NATIVE = urllib.request.FTPHandler

    def ftp_open(self, req: object) -> object:
        return self._ask("ftp_open", a_request(req, "ftp_open"))


class CacheFTPHandler(FTPHandler, name="CacheFTPHandler"):
    """Opens `ftp:`, and keeps its connections for the next one."""

    __slots__ = ()

    _NATIVE = urllib.request.CacheFTPHandler

    def __init__(self) -> None:
        self._begin()

    delay = Setting("delay", _as_python)
    max_conns = Setting("max_conns", _as_python)
    soonest = Setting("soonest", _as_python)

    def setTimeout(self, t: object) -> NoneClass:
        """How many seconds a connection no one uses is kept."""
        return self._ask("setTimeout", _timeout(t, "setTimeout"))

    def setMaxConns(self, m: object) -> NoneClass:
        """How many connections are kept."""
        return self._ask("setMaxConns", an_int(m, "setMaxConns", "m"))

    def check_cache(self) -> NoneClass:
        """Close the connections kept too long."""
        return self._cached("check_cache")

    def clear_cache(self) -> NoneClass:
        """Close every connection."""
        return self._cached("clear_cache")

    def _cached(self, name: str) -> NoneClass:
        # Python looks for the soonest to close, and fails where there is none.
        if not self._native.timeout:
            raise mirrors.ValueError(f"{type(self).__name__} has no connection open")
        return self._ask(name)


class DataHandler(BaseHandler, name="DataHandler"):
    """Opens `data:`."""

    __slots__ = ()

    _NATIVE = urllib.request.DataHandler

    def data_open(self, req: object) -> object:
        return self._ask("data_open", a_request(req, "data_open"))


class UnknownHandler(BaseHandler, name="UnknownHandler"):
    """Refuses a scheme no other handler opens."""

    __slots__ = ()

    _NATIVE = urllib.request.UnknownHandler

    def unknown_open(self, req: object) -> object:
        return self._ask("unknown_open", a_request(req, "unknown_open"))


# --- the opener ---------------------------------------------------------------


def _addheaders(value: object, _name: str) -> object:
    raw = to_python(value)
    if isinstance(raw, list) and all(
        isinstance(pair, tuple) and len(pair) == 2 and isinstance(pair[0], str)
        for pair in raw
    ):
        return lent(value)
    raise mirrors.TypeError(
        "addheaders must be a list of (name, value) tuples, "
        f"got {_kind(value)} — "
        'as in opener.addheaders = [("User-agent", "poop")]'
    )


class OpenerDirector(Crossed, name="OpenerDirector"):
    """Opens an address by asking its handlers."""

    __slots__ = ()

    _NATIVE = urllib.request.OpenerDirector

    def __init__(self) -> None:
        self._begin()

    addheaders = Setting("addheaders", _addheaders, read=live)

    handlers = property(lambda self: seen(self._native.handlers))
    handle_open = property(lambda self: seen(self._native.handle_open))
    handle_error = property(lambda self: seen(self._native.handle_error))
    process_request = property(lambda self: seen(self._native.process_request))
    process_response = property(lambda self: seen(self._native.process_response))

    def add_handler(self, handler: object) -> NoneClass:
        return self._ask("add_handler", _a_handler(handler, "add_handler"))

    def open(
        self, fullurl: Str | Request, data: object = None, timeout: object = None
    ) -> object:
        """The response to a `str` or a `Request`."""
        known = isinstance(fullurl, Request) or _programs(fullurl)
        address = native(fullurl) if known else _target(fullurl, "open's fullurl")
        return self._ask(
            "open", address, _data(data, "open"), _timeout(timeout, "open")
        )

    def error(self, proto: Str, *args: object) -> object:
        """What the error handlers of a scheme answer."""
        return self._ask("error", _a_str(proto, "error", "proto"), *map(native, args))

    def close(self) -> NoneClass:
        return self._ask("close")


def _a_handler(value: object, selector: str) -> Any:  # noqa: ANN401 — a handler of Python's
    if isinstance(value, _Handler):
        return native(value)
    raise mirrors.TypeError(
        f"#{selector} expects a handler, got {_kind(value)} — "
        "as in class Seen(Urllib.request.BaseHandler)"
    )


@final
class RequestModule(Object, name="Urllib.request"):
    """Python's `urllib.request`, as a class: `Urllib.request.urlopen(url)`.

    `tests/test_types/test_urllib_request.py` holds it to `__all__`.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Urllib.request has no instances — send its functions to it, "
            'as in Urllib.request.urlopen("https://example.com")'
        )

    Request = Request
    OpenerDirector = OpenerDirector
    BaseHandler = BaseHandler
    HTTPErrorProcessor = HTTPErrorProcessor
    HTTPDefaultErrorHandler = HTTPDefaultErrorHandler
    HTTPRedirectHandler = HTTPRedirectHandler
    HTTPCookieProcessor = HTTPCookieProcessor
    ProxyHandler = ProxyHandler
    HTTPPasswordMgr = HTTPPasswordMgr
    HTTPPasswordMgrWithDefaultRealm = HTTPPasswordMgrWithDefaultRealm
    HTTPPasswordMgrWithPriorAuth = HTTPPasswordMgrWithPriorAuth
    AbstractBasicAuthHandler = AbstractBasicAuthHandler
    HTTPBasicAuthHandler = HTTPBasicAuthHandler
    ProxyBasicAuthHandler = ProxyBasicAuthHandler
    AbstractDigestAuthHandler = AbstractDigestAuthHandler
    HTTPDigestAuthHandler = HTTPDigestAuthHandler
    ProxyDigestAuthHandler = ProxyDigestAuthHandler
    HTTPHandler = HTTPHandler
    HTTPSHandler = HTTPSHandler
    FileHandler = FileHandler
    FTPHandler = FTPHandler
    CacheFTPHandler = CacheFTPHandler
    DataHandler = DataHandler
    UnknownHandler = UnknownHandler

    @staticmethod
    def build_opener(*handlers: object) -> OpenerDirector:
        """An opener of the handlers given, each an object or a class, and of
        Python's own for what none of them does."""
        made = [
            _a_handler(each() if isinstance(each, type) else each, "build_opener")
            for each in handlers
        ]
        return seen(answer(urllib.request.build_opener, *made))

    @staticmethod
    def install_opener(opener: object) -> NoneClass:
        """Have `urlopen` ask `opener` from now on, or none for Python's own."""
        if not _is_absent(opener) and not isinstance(opener, OpenerDirector):
            raise mirrors.TypeError(
                f"#install_opener expects an OpenerDirector, got {_kind(opener)}"
            )
        urllib.request.install_opener(native(opener))
        return none

    @staticmethod
    def urlopen(
        url: Str | Request,
        data: object = None,
        timeout: object = None,
        *,
        context: object = None,
    ) -> _Response:
        return seen(
            answer(
                urllib.request.urlopen,
                _target(url, "urlopen's url"),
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
