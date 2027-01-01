"""`HTTPStatus` and `HTTPMethod`, the two enums of Python's `http` package.

Injected under their own names, as `from http import HTTPStatus` makes them
(`doc/adr/0137-http-status-and-http-method-are-injected-under-their-own-names.md`),
the way ADR 103 injects the names a program imports from `enum`.

Each is a POOP enum (`IntEnum` and `StrEnum`) whose members are read off
CPython's own: every name, alias and value, and the `phrase` and
`description` each carries, so a status a later Python adds is a member here
without a change. Python reads those as attributes, and so does POOP (ADR 114).
"""

import http
from typing import TYPE_CHECKING, Never, cast, final

from poop.types import mirrors
from poop.types.boolean import to_boolean
from poop.types.enum_ import EnumType, IntEnum, StrEnum
from poop.types.http_client import ClientModule
from poop.types.http_cookiejar import CookiejarModule
from poop.types.http_cookies import CookiesModule
from poop.types.http_server import ServerModule
from poop.types.int import Int
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    import enum

    from poop.types.boolean import Boolean


def _native_status(member: object) -> http.HTTPStatus:
    return http.HTTPStatus(int(cast("Int", cast("enum.Enum", member)._value_)))


def _native_method(member: object) -> http.HTTPMethod:
    return http.HTTPMethod(str(cast("Str", cast("enum.Enum", member)._value_)))


class _HTTPStatus(IntEnum, name="HTTPStatus"):
    """The attributes of a status, answered by the native member of its value."""

    __slots__ = ()

    @property
    def phrase(self) -> Str:
        return Str(_native_status(self).phrase)

    @property
    def description(self) -> Str:
        return Str(_native_status(self).description)

    @property
    def is_informational(self) -> Boolean:
        return to_boolean(_native_status(self).is_informational)

    @property
    def is_success(self) -> Boolean:
        return to_boolean(_native_status(self).is_success)

    @property
    def is_redirection(self) -> Boolean:
        return to_boolean(_native_status(self).is_redirection)

    @property
    def is_client_error(self) -> Boolean:
        return to_boolean(_native_status(self).is_client_error)

    @property
    def is_server_error(self) -> Boolean:
        return to_boolean(_native_status(self).is_server_error)


class _HTTPMethod(StrEnum, name="HTTPMethod"):
    """The attribute of a method, answered by the native member of its value."""

    __slots__ = ()

    @property
    def description(self) -> Str:
        return Str(_native_method(self).description)


def _enum(name: str, base: type, members: dict[str, object]) -> type:
    # The members are copied from CPython's enum, aliases included, so a class
    # statement listing sixty-two statuses would only fall behind a later
    # Python. `EnumType` is called as a class statement calls it.
    namespace = EnumType.__prepare__(name, (base,))
    namespace["__module__"] = "__main__"
    namespace["__qualname__"] = name
    namespace["__slots__"] = ()
    for key, value in members.items():
        namespace[key] = value
    return EnumType(name, (base,), namespace, name=name)


HTTPStatus = _enum(
    "HTTPStatus",
    _HTTPStatus,
    {key: Int(int(m)) for key, m in http.HTTPStatus.__members__.items()},
)
HTTPMethod = _enum(
    "HTTPMethod",
    _HTTPMethod,
    {key: Str(str(m)) for key, m in http.HTTPMethod.__members__.items()},
)


@final
class Http(Object, name="Http"):
    """Python's `http` package, as a class: its modules and enums are attributes.

    Injected beside `HTTPStatus` and `HTTPMethod`, which stay in scope under
    their own names (ADR 137), as `http.HTTPStatus` and `from http import
    HTTPStatus` both read in Python
    (`doc/adr/0140-http-is-an-injected-class-holding-client-and-cookies.md`);
    `server` serves requests through a program's handler class (ADR 146).
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Http has no instances — send its modules' classes messages, "
            'as in Http.client.HTTPConnection("example.com")'
        )

    HTTPStatus = HTTPStatus
    HTTPMethod = HTTPMethod
    client = ClientModule
    cookies = CookiesModule
    cookiejar = CookiejarModule
    server = ServerModule
