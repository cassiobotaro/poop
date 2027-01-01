"""`Http.cookiejar`: Python's `http.cookiejar`, as a class held by `Http`.

A jar keeps the cookies servers set and puts them on the requests that follow,
as its policy allows. Python's jar and policy do the work, and send a program's
object what its class overrides
(`doc/adr/0365-http-holds-cookiejar.md`).
"""

import http.cookiejar
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._conversion import seconds_of
from poop.types._hooked import past
from poop.types._iterable_mixin import _IterableMixin
from poop.types._raised import reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._settings import Setting
from poop.types._taken import walked
from poop.types._unwrap import _is_absent
from poop.types.exceptions import module_mirror
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import a_segment
from poop.types.urllib_crossing import (
    Crossed,
    _programs,
    a_flag,
    a_request,
    a_response,
    native,
    seen,
)
from poop.types.urllib_request import _a_str, _kind, _mirrored

if TYPE_CHECKING:
    from collections.abc import Iterator

    from poop.types.boolean import Boolean
    from poop.types.list import List
    from poop.types.none import NoneClass
    from poop.types.string import Str
    from poop.types.tuple import Tuple

LoadError = module_mirror(http.cookiejar.LoadError, "OSError")


def _as_python(value: object, _name: str) -> object:
    return to_python(value)


def _a_text(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else _a_str(value, selector, role)


def _a_number(value: object, selector: str, role: str) -> float | None:
    if _is_absent(value):
        return None
    raw = seconds_of(value)
    if raw is not MISSING:
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a number or none, got {_kind(value)}"
    )


# --- cookies ------------------------------------------------------------------


class Cookie(Crossed, name="Cookie"):
    """One cookie, as a jar keeps it. `value` and the others may be assigned."""

    __slots__ = ()

    _NATIVE = http.cookiejar.Cookie

    def __init__(  # noqa: PLR0913, PLR0917 — Python's own parameters
        self,
        version: object,
        name: Str,
        value: object,
        port: object,
        port_specified: object,
        domain: Str,
        domain_specified: object,
        domain_initial_dot: object,
        path: Str,
        path_specified: object,
        secure: object,
        expires: object,
        discard: object,
        comment: object,
        comment_url: object,
        rest: object,
        rfc2109: object = False,
    ) -> None:
        others = to_python(rest)
        if not isinstance(others, dict):
            raise mirrors.TypeError(f"#Cookie's rest must be a dict, got {_kind(rest)}")
        self._begin(
            an_int(version, "Cookie", "version", None),
            _a_str(name, "Cookie", "name"),
            _a_text(value, "Cookie", "value"),
            _a_text(port, "Cookie", "port"),
            a_flag(port_specified, "Cookie", "port_specified"),
            _a_str(domain, "Cookie", "domain"),
            a_flag(domain_specified, "Cookie", "domain_specified"),
            a_flag(domain_initial_dot, "Cookie", "domain_initial_dot"),
            _a_str(path, "Cookie", "path"),
            a_flag(path_specified, "Cookie", "path_specified"),
            a_flag(secure, "Cookie", "secure"),
            _a_number(expires, "Cookie", "expires"),
            a_flag(discard, "Cookie", "discard"),
            _a_text(comment, "Cookie", "comment"),
            _a_text(comment_url, "Cookie", "comment_url"),
            others,
            a_flag(rfc2109, "Cookie", "rfc2109"),
        )

    version = Setting("version", _as_python)
    name = Setting("name", _as_python)
    value = Setting("value", _as_python)
    port = Setting("port", _as_python)
    port_specified = Setting("port_specified", _as_python)
    domain = Setting("domain", _as_python)
    domain_specified = Setting("domain_specified", _as_python)
    domain_initial_dot = Setting("domain_initial_dot", _as_python)
    path = Setting("path", _as_python)
    path_specified = Setting("path_specified", _as_python)
    secure = Setting("secure", _as_python)
    expires = Setting("expires", _as_python)
    discard = Setting("discard", _as_python)
    comment = Setting("comment", _as_python)
    comment_url = Setting("comment_url", _as_python)
    rfc2109 = Setting("rfc2109", _as_python)

    def has_nonstandard_attr(self, name: Str) -> Boolean:
        return self._ask(
            "has_nonstandard_attr", _a_str(name, "has_nonstandard_attr", "name")
        )

    def get_nonstandard_attr(self, name: Str, default: object = None) -> object:
        asked = _a_str(name, "get_nonstandard_attr", "name")
        return self._ask("get_nonstandard_attr", asked, to_python(default))

    def set_nonstandard_attr(self, name: Str, value: object) -> NoneClass:
        asked = _a_str(name, "set_nonstandard_attr", "name")
        return self._ask("set_nonstandard_attr", asked, to_python(value))

    def is_expired(self, now: object = None) -> Boolean:
        return self._ask("is_expired", _a_number(now, "is_expired", "now"))

    def __str__(self) -> str:
        return str(self._native)

    def __repr__(self) -> str:
        return repr(self._native)


def _a_cookie(value: object, selector: str) -> Any:  # noqa: ANN401 — a cookie of Python's
    if isinstance(value, Cookie):
        return native(value)
    raise mirrors.TypeError(
        f"#{selector}'s cookie must be a Cookie, got {_kind(value)}"
    )


# --- policies -----------------------------------------------------------------


class CookiePolicy(Crossed, name="CookiePolicy"):
    """Says which cookies a jar takes, and which it sends back.

    A program extends it, writes `netscape`, `rfc2965` and `hide_cookie2`, and
    answers `set_ok` and `return_ok`.
    """

    __slots__ = ()

    _NATIVE = http.cookiejar.CookiePolicy

    def __init__(self) -> None:
        self._begin()

    netscape = Setting("netscape", _as_python)
    rfc2965 = Setting("rfc2965", _as_python)
    rfc2109_as_netscape = Setting("rfc2109_as_netscape", _as_python)
    hide_cookie2 = Setting("hide_cookie2", _as_python)

    def set_ok(self, cookie: Cookie, request: object) -> Boolean:
        return self._about("set_ok", cookie, request)

    def return_ok(self, cookie: Cookie, request: object) -> Boolean:
        return self._about("return_ok", cookie, request)

    def domain_return_ok(self, domain: Str, request: object) -> Boolean:
        return self._ask(
            "domain_return_ok",
            _a_str(domain, "domain_return_ok", "domain"),
            a_request(request, "domain_return_ok", "request"),
        )

    def path_return_ok(self, path: Str, request: object) -> Boolean:
        return self._ask(
            "path_return_ok",
            _a_str(path, "path_return_ok", "path"),
            a_request(request, "path_return_ok", "request"),
        )

    def _about(self, name: str, cookie: object, request: object) -> Boolean:
        return self._ask(
            name, _a_cookie(cookie, name), a_request(request, name, "request")
        )


def _domains(value: object, selector: str) -> list[str] | None:
    if _is_absent(value):
        return None
    if (each := walked(value)) is None:
        raise mirrors.TypeError(
            f"#{selector}'s domains must be a collection of str, got {_kind(value)}"
        )
    return [_a_str(domain, selector, "domains") for domain in each]


_DEFAULT = http.cookiejar.DefaultCookiePolicy


def _constant(name: str) -> Setting:
    return Setting(name, _as_python, to_poop(getattr(_DEFAULT, name)))


class DefaultCookiePolicy(CookiePolicy, name="DefaultCookiePolicy"):
    """The rules browsers follow: each `set_ok_*` and `return_ok_*` is one."""

    __slots__ = ()

    _NATIVE = _DEFAULT

    DomainStrictNoDots = _constant("DomainStrictNoDots")
    DomainStrictNonDomain = _constant("DomainStrictNonDomain")
    DomainRFC2965Match = _constant("DomainRFC2965Match")
    DomainLiberal = _constant("DomainLiberal")
    DomainStrict = _constant("DomainStrict")

    def __init__(  # noqa: PLR0913, PLR0917 — Python's own parameters
        self,
        blocked_domains: object = None,
        allowed_domains: object = None,
        netscape: object = True,
        rfc2965: object = False,
        rfc2109_as_netscape: object = None,
        hide_cookie2: object = False,
        strict_domain: object = False,
        strict_rfc2965_unverifiable: object = True,
        strict_ns_unverifiable: object = False,
        strict_ns_domain: object = 0,
        strict_ns_set_initial_dollar: object = False,
        strict_ns_set_path: object = False,
        secure_protocols: object = None,
    ) -> None:
        name = "DefaultCookiePolicy"
        kwargs: dict[str, object] = {}
        if (protocols := _domains(secure_protocols, name)) is not None:
            kwargs["secure_protocols"] = tuple(protocols)
        self._begin(
            _domains(blocked_domains, name),
            _domains(allowed_domains, name),
            a_flag(netscape, name, "netscape"),
            a_flag(rfc2965, name, "rfc2965"),
            None
            if _is_absent(rfc2109_as_netscape)
            else a_flag(rfc2109_as_netscape, name, "rfc2109_as_netscape"),
            a_flag(hide_cookie2, name, "hide_cookie2"),
            a_flag(strict_domain, name, "strict_domain"),
            a_flag(strict_rfc2965_unverifiable, name, "strict_rfc2965_unverifiable"),
            a_flag(strict_ns_unverifiable, name, "strict_ns_unverifiable"),
            an_int(strict_ns_domain, name, "strict_ns_domain"),
            a_flag(strict_ns_set_initial_dollar, name, "strict_ns_set_initial_dollar"),
            a_flag(strict_ns_set_path, name, "strict_ns_set_path"),
            **kwargs,
        )

    strict_domain = Setting("strict_domain", _as_python)
    strict_rfc2965_unverifiable = Setting("strict_rfc2965_unverifiable", _as_python)
    strict_ns_unverifiable = Setting("strict_ns_unverifiable", _as_python)
    strict_ns_domain = Setting("strict_ns_domain", _as_python)
    strict_ns_set_initial_dollar = Setting("strict_ns_set_initial_dollar", _as_python)
    strict_ns_set_path = Setting("strict_ns_set_path", _as_python)
    secure_protocols = Setting("secure_protocols", _as_python)

    def blocked_domains(self) -> Tuple:
        return self._ask("blocked_domains")

    def set_blocked_domains(self, blocked_domains: object) -> NoneClass:
        listed = _domains(blocked_domains, "set_blocked_domains")
        return self._ask("set_blocked_domains", listed or ())

    def is_blocked(self, domain: Str) -> Boolean:
        return self._ask("is_blocked", _a_str(domain, "is_blocked", "domain"))

    def allowed_domains(self) -> Tuple | NoneClass:
        return self._ask("allowed_domains")

    def set_allowed_domains(self, allowed_domains: object) -> NoneClass:
        return self._ask(
            "set_allowed_domains", _domains(allowed_domains, "set_allowed_domains")
        )

    def is_not_allowed(self, domain: Str) -> Boolean:
        return self._ask("is_not_allowed", _a_str(domain, "is_not_allowed", "domain"))

    def set_ok_version(self, cookie: Cookie, request: object) -> Boolean:
        return self._about("set_ok_version", cookie, request)

    def set_ok_verifiability(self, cookie: Cookie, request: object) -> Boolean:
        return self._about("set_ok_verifiability", cookie, request)

    def set_ok_name(self, cookie: Cookie, request: object) -> Boolean:
        return self._about("set_ok_name", cookie, request)

    def set_ok_path(self, cookie: Cookie, request: object) -> Boolean:
        return self._about("set_ok_path", cookie, request)

    def set_ok_domain(self, cookie: Cookie, request: object) -> Boolean:
        return self._about("set_ok_domain", cookie, request)

    def set_ok_port(self, cookie: Cookie, request: object) -> Boolean:
        return self._about("set_ok_port", cookie, request)

    def return_ok_version(self, cookie: Cookie, request: object) -> Boolean:
        return self._about("return_ok_version", cookie, request)

    def return_ok_verifiability(self, cookie: Cookie, request: object) -> Boolean:
        return self._about("return_ok_verifiability", cookie, request)

    def return_ok_secure(self, cookie: Cookie, request: object) -> Boolean:
        return self._about("return_ok_secure", cookie, request)

    def return_ok_expires(self, cookie: Cookie, request: object) -> Boolean:
        self._told_the_time("return_ok_expires")
        return self._about("return_ok_expires", cookie, request)

    def return_ok_port(self, cookie: Cookie, request: object) -> Boolean:
        return self._about("return_ok_port", cookie, request)

    def return_ok_domain(self, cookie: Cookie, request: object) -> Boolean:
        return self._about("return_ok_domain", cookie, request)

    def return_ok(self, cookie: Cookie, request: object) -> Boolean:
        self._told_the_time("return_ok")
        return super().return_ok(cookie, request)

    def _told_the_time(self, selector: str) -> None:
        if not hasattr(self._native, "_now"):
            raise mirrors.AttributeError(
                f"#{selector} asks for the time a jar tells its policy — "
                "send the request to a jar, as in jar.add_cookie_header(request)"
            )


def _a_policy(value: object, selector: str) -> object:
    if isinstance(value, CookiePolicy) or _programs(value):
        return native(value)
    raise mirrors.TypeError(
        f"#{selector}'s policy must be a CookiePolicy, got {_kind(value)}"
    )


# --- jars ---------------------------------------------------------------------


class CookieJar(_IterableMixin[Cookie], Crossed, name="CookieJar"):
    """The cookies servers set, a collection of `Cookie`s."""

    __slots__ = ()

    _NATIVE = http.cookiejar.CookieJar

    def __init__(self, policy: object = None) -> None:
        self._begin(None if _is_absent(policy) else _a_policy(policy, "CookieJar"))

    def set_policy(self, policy: object) -> NoneClass:
        return self._ask("set_policy", _a_policy(policy, "set_policy"))

    def add_cookie_header(self, request: object) -> NoneClass:
        """Put on `request` the cookies that go with it."""
        return self._ask(
            "add_cookie_header", a_request(request, "add_cookie_header", "request")
        )

    def make_cookies(self, response: object, request: object) -> List:
        return self._between("make_cookies", response, request)

    def extract_cookies(self, response: object, request: object) -> NoneClass:
        """Keep the cookies `response` sets, as the policy allows."""
        return self._between("extract_cookies", response, request)

    def _between(self, name: str, response: object, request: object) -> Any:  # noqa: ANN401 — a List or none
        return self._ask(
            name, a_response(response, name), a_request(request, name, "request")
        )

    def set_cookie(self, cookie: Cookie) -> NoneClass:
        return self._ask("set_cookie", _a_cookie(cookie, "set_cookie"))

    def set_cookie_if_ok(self, cookie: Cookie, request: object) -> NoneClass:
        return self._ask(
            "set_cookie_if_ok",
            _a_cookie(cookie, "set_cookie_if_ok"),
            a_request(request, "set_cookie_if_ok", "request"),
        )

    def clear(
        self, domain: object = None, path: object = None, name: object = None
    ) -> NoneClass:
        """Forget every cookie, or those of a domain, of a path, or of a name."""
        asked = [
            _a_text(value, "clear", role)
            for value, role in ((domain, "domain"), (path, "path"), (name, "name"))
        ]
        try:
            return self._ask("clear", *asked)
        except KeyError as exc:
            reraise_programs_own(exc)
            missing = "/".join(part for part in asked if part is not None)
            raise mirrors.KeyError(
                f"{type(self).__name__} has no cookie of {missing!r}"
            ) from None

    def clear_session_cookies(self) -> NoneClass:
        return self._ask("clear_session_cookies")

    def clear_expired_cookies(self) -> NoneClass:
        return self._ask("clear_expired_cookies")

    def __iter__(self) -> Iterator[Cookie]:
        return map(seen, iter(self._native))

    def len(self) -> Int:
        return Int(len(self._native))

    def __bool__(self) -> bool:
        return bool(len(self._native))

    def __str__(self) -> str:
        return str(self._native)

    def __repr__(self) -> str:
        return repr(self._native)


def _a_filename(value: object, selector: str) -> object:
    return None if _is_absent(value) else a_segment(value, selector)


class FileCookieJar(CookieJar, name="FileCookieJar"):
    """A jar kept in a file. `LWPCookieJar` and `MozillaCookieJar` say how."""

    __slots__ = ()

    _NATIVE = http.cookiejar.FileCookieJar

    def __init__(
        self,
        filename: object = None,
        delayload: object = False,
        policy: object = None,
    ) -> None:
        name = type(self).__name__
        self._begin(
            _a_filename(filename, name),
            a_flag(delayload, name, "delayload"),
            None if _is_absent(policy) else _a_policy(policy, name),
        )

    filename = Setting("filename", _a_filename)
    delayload = Setting("delayload", _as_python)

    def save(
        self,
        filename: object = None,
        ignore_discard: object = False,
        ignore_expires: object = False,
    ) -> NoneClass:
        return self._filed("save", filename, ignore_discard, ignore_expires)

    def load(
        self,
        filename: object = None,
        ignore_discard: object = False,
        ignore_expires: object = False,
    ) -> NoneClass:
        return self._filed("load", filename, ignore_discard, ignore_expires)

    def revert(
        self,
        filename: object = None,
        ignore_discard: object = False,
        ignore_expires: object = False,
    ) -> NoneClass:
        """Forget every cookie, and load the file again."""
        return self._filed("revert", filename, ignore_discard, ignore_expires)

    def _filed(self, name: str, filename: object, *ignored: object) -> NoneClass:
        discarded, expired = ignored
        if name == "save" and self._NATIVE is http.cookiejar.FileCookieJar:
            raise mirrors.NotImplementedError
        if not hasattr(self._native, "_really_load"):
            raise mirrors.AttributeError(
                f"{type(self).__name__} knows no format to read — "
                'as in Http.cookiejar.LWPCookieJar("cookies.txt")'
            )
        try:
            getattr(past(self._native), name)(
                _a_filename(filename, name),
                a_flag(discarded, name, "ignore_discard"),
                a_flag(expired, name, "ignore_expires"),
            )
        except http.cookiejar.LoadError as exc:
            reraise_programs_own(exc)
            raise LoadError(*exc.args) from None
        except (OSError, TypeError, ValueError) as exc:
            reraise_programs_own(exc)
            raise _mirrored(exc) from None
        return none


class LWPCookieJar(FileCookieJar, name="LWPCookieJar"):
    """A jar in the format of Perl's `libwww`, which keeps every attribute."""

    __slots__ = ()

    _NATIVE = http.cookiejar.LWPCookieJar

    def as_lwp_str(
        self, ignore_discard: object = True, ignore_expires: object = True
    ) -> Str:
        return self._ask(
            "as_lwp_str",
            a_flag(ignore_discard, "as_lwp_str", "ignore_discard"),
            a_flag(ignore_expires, "as_lwp_str", "ignore_expires"),
        )


class MozillaCookieJar(FileCookieJar, name="MozillaCookieJar"):
    """A jar in the format of `cookies.txt`, which `curl` reads too."""

    __slots__ = ()

    _NATIVE = http.cookiejar.MozillaCookieJar


def a_jar(value: object, selector: str) -> Any:  # noqa: ANN401 — a jar of Python's
    if isinstance(value, CookieJar) or _programs(value):
        return native(value)
    raise mirrors.TypeError(
        f"#{selector}'s cookiejar must be a CookieJar, got {_kind(value)}"
    )


@final
class CookiejarModule(Object, name="Http.cookiejar"):
    """Python's `http.cookiejar`, as a class: `Http.cookiejar.CookieJar()`."""

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Http.cookiejar has no instances — build one of its jars, "
            "as in Http.cookiejar.CookieJar()"
        )

    Cookie = Cookie
    CookieJar = CookieJar
    CookiePolicy = CookiePolicy
    DefaultCookiePolicy = DefaultCookiePolicy
    FileCookieJar = FileCookieJar
    LWPCookieJar = LWPCookieJar
    MozillaCookieJar = MozillaCookieJar
    LoadError = LoadError
