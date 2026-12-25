"""The exceptions of `http.client` and `http.cookies`, mirrored as ADR 34 mirrors the builtins.

Kept apart from the classes that raise them, so `Urllib.request`, which
raises `http.client`'s too, reaches them without importing `Http.client`.
Every one descends from `HTTPException`'s mirror as it does in Python, except
`RemoteDisconnected`, which is also a `ConnectionResetError` in Python and is
here a `BadStatusLine` alone: a mirror has one parent.
"""

import http.client
import http.cookies
from typing import TYPE_CHECKING

from poop.types._error_fields import built, copied
from poop.types.exceptions import module_mirror

if TYPE_CHECKING:
    from poop.types.exceptions import Mirror

HTTPException = module_mirror(http.client.HTTPException, "Exception")

# In the order `http.client` defines them, each after its parent.
_TREE: tuple[tuple[type[BaseException], str], ...] = (
    (http.client.NotConnected, "HTTPException"),
    (http.client.InvalidURL, "HTTPException"),
    (http.client.UnknownProtocol, "HTTPException"),
    (http.client.UnknownTransferEncoding, "HTTPException"),
    (http.client.UnimplementedFileMode, "HTTPException"),
    (http.client.IncompleteRead, "HTTPException"),
    (http.client.ImproperConnectionState, "HTTPException"),
    (http.client.CannotSendRequest, "ImproperConnectionState"),
    (http.client.CannotSendHeader, "ImproperConnectionState"),
    (http.client.ResponseNotReady, "ImproperConnectionState"),
    (http.client.BadStatusLine, "HTTPException"),
    (http.client.LineTooLong, "HTTPException"),
    (http.client.RemoteDisconnected, "BadStatusLine"),
)


# The classes Python builds from their parts, and the fields each keeps.
_BUILT: dict[type[BaseException], tuple[str, ...]] = {
    http.client.UnknownProtocol: ("version",),
    http.client.IncompleteRead: ("partial", "expected"),
    http.client.BadStatusLine: ("line",),
    http.client.RemoteDisconnected: ("line",),
    http.client.LineTooLong: (),
}

CLIENT_ERRORS: dict[str, type[Mirror]] = {"HTTPException": HTTPException}
for _native, _parent in _TREE:
    CLIENT_ERRORS[_native.__name__] = module_mirror(
        _native,
        CLIENT_ERRORS[_parent],
        built(_native, *_BUILT[_native]) if _native in _BUILT else None,
    )

CookieError = module_mirror(http.cookies.CookieError, "Exception")


def client_error(exc: http.client.HTTPException) -> BaseException:
    """`exc` as the mirror of its class, worded as Python words it."""
    mirror = CLIENT_ERRORS[type(exc).__name__]
    return copied(mirror, exc)
