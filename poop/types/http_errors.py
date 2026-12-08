"""The exceptions of `http.client` and `http.cookies`, mirrored as ADR 34 mirrors the builtins.

Kept apart from the classes that raise them, so `Urllib.request`, which
raises `http.client`'s too, reaches them without importing `Http.client`.
Every one descends from `HTTPException`'s mirror as it does in Python, except
`RemoteDisconnected`, which is also a `ConnectionResetError` in Python and is
here a `BadStatusLine` alone: a mirror has one parent.
"""

import http.client
import http.cookies
from typing import TYPE_CHECKING, Any, cast

from poop.types._bridge import to_poop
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


def _attribute(name: str) -> property:
    """An attribute `http.client` sets in `__init__`, answered as a POOP value."""

    def read(self: BaseException) -> object:
        return to_poop(vars(self).get(name))

    read.__name__ = name
    return property(read)


def _incomplete_read(self: BaseException) -> str:
    """Python's sentence, `IncompleteRead(2 bytes read, 3 more expected)`.

    Read off the native `__repr__`, which Python's `__str__` answers: the
    mirror's own `__repr__` is POOP's.
    """
    return http.client.IncompleteRead.__repr__(cast("Any", self))


# What each class answers beyond every exception, as Python's instance does.
_NAMESPACES: dict[str, dict[str, object]] = {
    "UnknownProtocol": {"version": _attribute("version")},
    "IncompleteRead": {
        "partial": _attribute("partial"),
        "expected": _attribute("expected"),
        "__str__": _incomplete_read,
    },
    "BadStatusLine": {"line": _attribute("line")},
}

CLIENT_ERRORS: dict[str, type[Mirror]] = {"HTTPException": HTTPException}
for _native, _parent in _TREE:
    CLIENT_ERRORS[_native.__name__] = module_mirror(
        _native, CLIENT_ERRORS[_parent], _NAMESPACES.get(_native.__name__)
    )

CookieError = module_mirror(http.cookies.CookieError, "Exception")


def client_error(exc: http.client.HTTPException) -> BaseException:
    """`exc` as the mirror of its class, worded as Python words it."""
    mirror = CLIENT_ERRORS[type(exc).__name__]
    # Copied, not rebuilt: `LineTooLong` and `IncompleteRead` word their
    # arguments in `__init__`, and a second pass would word them twice.
    copy = mirror.__new__(mirror, *exc.args)
    copy.args = exc.args
    vars(copy).update(vars(exc))
    return copy
