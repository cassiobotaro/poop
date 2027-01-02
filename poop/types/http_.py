"""Python's `http` package, as the injected `Http`.

Its two enums are `poop/types/http_status.py`'s, and its modules each have a
file of their own.
"""

from typing import Never, final

from poop.types import mirrors
from poop.types.http_client import ClientModule
from poop.types.http_cookiejar import CookiejarModule
from poop.types.http_cookies import CookiesModule
from poop.types.http_server import ServerModule
from poop.types.http_status import HTTPMethod, HTTPStatus
from poop.types.object import Object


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
