"""What passes between a program's objects and the openers of `urllib.request`.

An opener hands its handlers the request, the response and the headers, and a
cookie jar hands them to its policy. Each is Python's own object, which the
program sees as the mirror that stands for it, the same one while the program
holds it (`doc/adr/0364-urllib-request-holds-openers-a-program-extends.md`).
"""

import email.message
import http.client
import socket
import urllib.error
import urllib.request
import urllib.response
import weakref
from typing import TYPE_CHECKING, Any, ClassVar, cast

from poop.types import mirrors
from poop.types._bridge import to_poop, to_python
from poop.types._hooked import crossing, past, stands_for
from poop.types._raised import reraise_programs_own
from poop.types._selectors import is_message
from poop.types._settings import opened
from poop.types._unequal import programs_own
from poop.types._unwrap import _is_absent, as_flag
from poop.types.dict import Dict
from poop.types.exceptions import PoopExcMeta
from poop.types.http_message import HTTPMessage
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.tuple import Tuple
from poop.types.urllib_request import (
    HTTPError,
    HTTPResponse,
    Request,
    _kind,
    _mirrored,
    _Response,
    addinfourl,
)
from poop.types.urllib_request import answer as _answer
lazy from poop.types.email_ import Message, _poop

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

# How each of Python's classes is seen, asked in the order of its bases.
_SEEN: dict[type, Callable[[Any], Any]] = {
    urllib.request.Request: Request._around,
    http.client.HTTPResponse: HTTPResponse._of,
    urllib.response.addinfourl: addinfourl._of,
    http.client.HTTPMessage: HTTPMessage._of,
    email.message.Message: lambda native: _poop(native),  # noqa: PLW0108 — read late
}


# The mirror a program holds of each object of Python's. Kept weakly: one that
# is no object of the program's class holds nothing of its own.
_HELD: weakref.WeakKeyDictionary[Any, weakref.ref[Any]] = weakref.WeakKeyDictionary()


class Lent:
    """An object of the program's where Python takes any that answers it."""

    def __init__(self, poop: object) -> None:
        self._poop = poop

    def __getattr__(self, name: str) -> Any:  # noqa: ANN401 — whatever the program's object answers
        if not is_message(name):
            raise AttributeError(name)
        held = getattr(self._poop, name)
        if not callable(held):
            return native(held)

        def send(*args: object, **kwargs: object) -> object:
            named = {key: seen(value) for key, value in kwargs.items()}
            return native(held(*map(seen, args), **named))

        return send


def seen(value: Any) -> Any:  # noqa: ANN401, PLR0911 — one answer for each kind
    """`value`, Python's, as the program has it."""
    if isinstance(value, Lent):
        return value._poop
    if value is cast("Any", socket)._GLOBAL_DEFAULT_TIMEOUT:
        return none
    if isinstance(value, BaseException):
        return value if isinstance(type(value), PoopExcMeta) else _mirrored(value)
    if (poop := stands_for(value)) is not None:
        return poop
    kind = type(value)
    if kind is list:
        return List(*map(seen, value))
    if kind is tuple:
        return Tuple(*map(seen, value))
    if kind is dict:
        return Dict._wrapping({to_poop(key): seen(value[key]) for key in value})
    for base in kind.__mro__:
        if base in _SEEN:
            return standing(value, _SEEN[base])
    return to_poop(value)


def standing(value: Any, make: Callable[[Any], Any]) -> Any:  # noqa: ANN401 — a mirror of `value`
    """The mirror of `value` the program holds already, or a new one."""
    held = _HELD.get(value)
    if held is not None and (poop := held()) is not None:
        return poop
    poop = make(value)
    _HELD[value] = weakref.ref(poop)
    return poop


def native(value: Any) -> Any:  # noqa: ANN401, PLR0911 — one answer for each kind
    """`seen` the other way."""
    if isinstance(value, (Crossed, Request, _Response)):
        held = value._native
        # Seen again, it is the object the program sent.
        _HELD.setdefault(held, weakref.ref(value))
        return held
    if isinstance(value, HTTPMessage):
        return value._message
    if isinstance(value, Message):
        return value._native
    if isinstance(value, List):
        return list(map(native, value))
    if isinstance(value, Tuple):
        return tuple(map(native, value))
    if type(value).__module__ == "__main__" and not isinstance(
        value, (type, BaseException)
    ):
        return Lent(value)
    return to_python(value)


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is Python's
    """`fn`'s answer, as the program has it, or its failure as its mirror."""
    try:
        return seen(_answer(fn, *args, **kwargs))
    except NotImplementedError as exc:
        reraise_programs_own(exc)
        raise mirrors.NotImplementedError(*exc.args) from None


class Crossed(Object, name="object"):
    """A mirror whose native object asks it for what the program overrides.

    The native object is there before `__init__`: Python's handlers and
    policies ask nothing of a subclass that writes one and sends no `super()`.
    """

    __slots__ = ("__weakref__", "_native")

    _native: Any

    # The class of Python's each mirror stands for.
    _NATIVE: ClassVar[type]

    # What Python looks a handler's messages up by, and no class declares.
    _ASKED: ClassVar[Callable[[str], object]] = staticmethod(lambda _name: False)

    def __new__(cls, *_args: object, **_kwargs: object) -> Any:  # noqa: ANN401 — an object of the class
        poop: Any = object.__new__(cls)
        opened(poop, _native_class(cls), _hooks(cls))
        return poop

    def __init_subclass__(cls, **kwargs: Any) -> None:  # noqa: ANN401 — the class statement's own
        super().__init_subclass__(**kwargs)
        if "_NATIVE" in vars(cls):
            _SEEN[cls._NATIVE] = cls._around

    @classmethod
    def _around(cls, value: object) -> Any:  # noqa: ANN401 — an object of the class
        poop: Any = object.__new__(cls)
        poop._native = value
        return poop

    def _begin(self, *args: object, **kwargs: object) -> None:
        answer(self._native.__init__, *args, **kwargs)

    def _ask(self, name: str, *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is Python's
        """What Python's own method answers, past an override of the program's."""
        return answer(getattr(past(self._native), name), *args, **kwargs)


def _native_class(cls: type) -> type:
    """The class of Python's behind `cls`, or one made of those of its bases."""
    found: list[type] = []
    for klass in cls.__mro__:
        kind = vars(klass).get("_NATIVE")
        if kind is not None and not any(issubclass(other, kind) for other in found):
            found.append(kind)
    return found[0] if len(found) == 1 else type(cls.__name__, tuple(found), {})


def _hooks(cls: Any) -> Mapping[str, Any]:  # noqa: ANN401 — a mirror
    """What Python sends an object of `cls`, which the program may override."""
    kind = _native_class(cls)
    names = {name for name in dir(kind) if is_message(name)} | {
        name
        for klass in cls.__mro__
        if klass.__module__ == "__main__"
        for name in vars(klass)
        if cls._ASKED(name)
    }
    return {
        name: crossing(name, seen, native)
        for name in names
        # A plain value, such as `handler_order`, is a `Setting`'s.
        if callable(getattr(kind, name, None))
        or (not hasattr(kind, name) and programs_own(cls, name))
    }


# --- what a handler, a jar or a policy is sent --------------------------------


def _programs(value: object) -> bool:
    return type(value).__module__ == "__main__"


def a_request(value: object, selector: str, role: str = "req") -> Any:  # noqa: ANN401 — a request of Python's
    if isinstance(value, Request) or _programs(value):
        return native(value)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a Request, got {_kind(value)}"
    )


def a_response(value: object, selector: str, role: str = "response") -> Any:  # noqa: ANN401 — a response of Python's
    if isinstance(value, (_Response, HTTPError)) or _programs(value):
        return native(value)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a response, got {_kind(value)}"
    )


def headers(value: object, selector: str, role: str = "headers") -> Any:  # noqa: ANN401 — headers of Python's
    if isinstance(value, (HTTPMessage, Message)) or _programs(value):
        return native(value)
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be an HTTPMessage, got {_kind(value)}"
    )


def a_flag(value: object, selector: str, role: str, default: bool = False) -> bool:
    if _is_absent(value):
        return default
    if (flag := as_flag(value)) is not None:
        return flag
    raise mirrors.TypeError(f"#{selector}'s {role} must be a bool, got {_kind(value)}")
