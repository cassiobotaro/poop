"""`HTTPMessage`, the headers of a request or a response as a POOP value.

Python answers `http.client.HTTPMessage`, an `email.message.Message`, for a
response's `headers` and `info()`. A name is looked up with any case, a
missing one answers `None`, and a name may repeat (`Set-Cookie`). The messages
here are the ones Python's has, with subscripting spelled `at` and `in`
spelled `includes`, as on every POOP mapping.
"""

from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._bridge import to_poop
from poop.types._message import article
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    import email.message

    from poop.types.boolean import Boolean


def _name(value: object, selector: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s name must be a str, got {article(type(value).__name__)}"
    )


def _text(value: object) -> object:
    return none if value is None else Str(str(value))


@final
class HTTPMessage(Object, name="HTTPMessage"):
    """Headers: `response.headers.get("Content-Type")`."""

    __slots__ = (
        "__weakref__",
        "_message",
    )

    _message: email.message.Message

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "HTTPMessage has no constructor — a response answers one, "
            'as in Urllib.request.urlopen("https://example.com").headers'
        )

    @classmethod
    def _of(cls, native: email.message.Message) -> HTTPMessage:
        message = object.__new__(cls)
        message._message = native
        return message

    def at(self, name: Str) -> object:
        return _text(self._message[_name(name, "at")])

    def get(self, name: Str, failobj: object = None) -> object:
        value = self._message.get(_name(name, "get"))
        if value is None:
            return none if _is_absent(failobj) else failobj
        return Str(str(value))

    def get_all(self, name: Str, failobj: object = None) -> object:
        values = self._message.get_all(_name(name, "get_all"))
        if values is None:
            return none if _is_absent(failobj) else failobj
        return List(*(Str(str(v)) for v in values))

    def includes(self, name: Str) -> Boolean:
        return to_boolean(_name(name, "includes") in self._message)

    def keys(self) -> List:
        return List(*(Str(k) for k in self._message.keys()))  # noqa: SIM118 — a Message, not a dict

    def values(self) -> List:
        return List(*(Str(str(v)) for v in self._message.values()))

    def items(self) -> List:
        return List(*(Tuple(Str(k), Str(str(v))) for k, v in self._message.items()))

    def len(self) -> Int:
        return Int(len(self._message))

    def __bool__(self) -> bool:
        return bool(self._message)

    def get_content_type(self) -> Str:
        return Str(self._message.get_content_type())

    def get_content_maintype(self) -> Str:
        return Str(self._message.get_content_maintype())

    def get_content_subtype(self) -> Str:
        return Str(self._message.get_content_subtype())

    def get_content_charset(self, failobj: object = None) -> object:
        charset: Any = self._message.get_content_charset()
        if charset is None:
            return none if _is_absent(failobj) else failobj
        return to_poop(charset)

    def as_string(self) -> Str:
        return Str(self._message.as_string())

    def __str__(self) -> str:
        return self._message.as_string()
