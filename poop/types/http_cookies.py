"""`Http.cookies`: Python's `http.cookies`, as a class held by `Http`.

Reached as an attribute of `Http`
(`doc/adr/0140-http-is-an-injected-class-holding-client-and-cookies.md`).
A cookie jar maps names to `Morsel`s, as Python's does: `at` and `at_put` are
its `[]`, and every other message is Python's method under its name. A
`Morsel` maps its attributes, `path`, `expires` and the rest, the same way,
with `key`, `value` and `coded_value` as attributes (ADR 114).

`js_output` is left out: Python 3.15 deprecates it for removal in 3.19.
"""

import http.cookies
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._at import no_key
from poop.types._bridge import to_poop, to_python
from poop.types._hooked import hooked, past
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unequal import unequal
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.http_errors import CookieError
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple
from poop.types.urllib_request import _a_str, _kind

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass


def _cookie_answer[R](fn: Callable[..., R], *args: object) -> R:
    """`fn`'s answer, with `http.cookies.CookieError` raised as its mirror."""
    try:
        return fn(*args)
    except http.cookies.CookieError as exc:
        reraise_programs_own(exc)
        raise CookieError(*exc.args) from None


def _attrs(value: object, selector: str) -> list[str] | None:
    if _is_absent(value):
        return None
    native = to_python(value)
    if isinstance(native, list | tuple) and all(isinstance(a, str) for a in native):
        return list(native)
    raise mirrors.TypeError(
        f"#{selector}'s attrs must be a list of strs or none, got {_kind(value)}"
    )


def _attribute_value(value: object) -> object:
    """A morsel attribute as Python stores it: a `str`, or `True` for a flag."""
    raw = to_python(value)
    if isinstance(raw, bool | str | int):
        return raw
    raise mirrors.TypeError(
        f"a Morsel attribute must be a str, an int or a boolean, got {_kind(value)}"
    )


@final
class Morsel(Object, name="Morsel"):
    """One cookie: its key, its value, and attributes such as `path` and `expires`."""

    __slots__ = ("_native",)

    _native: http.cookies.Morsel[Any]

    def __init__(self) -> None:
        self._native = http.cookies.Morsel()

    @classmethod
    def _of(cls, native: http.cookies.Morsel[Any]) -> Morsel:
        morsel = object.__new__(cls)
        morsel._native = native
        return morsel

    @property
    def key(self) -> object:
        return to_poop(self._native.key)

    @property
    def value(self) -> object:
        return to_poop(self._native.value)

    @property
    def coded_value(self) -> object:
        return to_poop(self._native.coded_value)

    def set(self, key: Str, val: Str, coded_val: Str) -> NoneClass:
        _cookie_answer(
            self._native.set,
            _a_str(key, "set", "key"),
            _a_str(val, "set", "val"),
            _a_str(coded_val, "set", "coded_val"),
        )
        return none

    def isReservedKey(self, K: Str) -> Boolean:  # noqa: N803 — Python's names
        return to_boolean(self._native.isReservedKey(_a_str(K, "isReservedKey", "K")))

    def at(self, K: Str) -> object:  # noqa: N803 — Python's name
        name = _a_str(K, "at", "K")
        if name not in self._native:
            raise no_key(self, name)
        return to_poop(self._native[name])

    def at_put(self, K: Str, V: object) -> object:  # noqa: N803 — Python's names
        _cookie_answer(
            self._native.__setitem__, _a_str(K, "at_put", "K"), _attribute_value(V)
        )
        return V

    def get(self, K: Str, default: object = None) -> object:  # noqa: N803 — Python's name
        name = _a_str(K, "get", "K")
        if name not in self._native:
            return none if _is_absent(default) else default
        return to_poop(self._native[name])

    def includes(self, K: Str) -> Boolean:  # noqa: N803 — Python's name
        return to_boolean(_a_str(K, "includes", "K") in self._native)

    def keys(self) -> List:
        return List(*(Str(k) for k in self._native))

    def values(self) -> List:
        return List(*(to_poop(v) for v in self._native.values()))

    def items(self) -> List:
        return List(*(Tuple(Str(k), to_poop(v)) for k, v in self._native.items()))

    def len(self) -> Int:
        return Int(len(self._native))

    def update(self, values: object) -> NoneClass:
        native = to_python(values)
        if not isinstance(native, dict):
            raise mirrors.TypeError(
                f"#update's values must be a dict, got {_kind(values)}"
            )
        _cookie_answer(self._native.update, native)
        return none

    def copy(self) -> Morsel:
        return Morsel._of(self._native.copy())

    def output(self, attrs: object = None, header: object = None) -> Str:
        return Str(
            self._native.output(
                _attrs(attrs, "output"),
                "Set-Cookie:"
                if _is_absent(header)
                else _a_str(header, "output", "header"),
            )
        )

    def OutputString(self, attrs: object = None) -> Str:
        return Str(self._native.OutputString(_attrs(attrs, "OutputString")))

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, Morsel):
            return unequal(other)
        return to_boolean(self._native == other._native)

    # Unhashable, as Python's: a morsel changes after it is made.
    __hash__ = None

    def __str__(self) -> str:
        return str(self._native)


def _coded(name: str) -> Callable[..., object]:
    """The hook of `value_decode` or `value_encode`, which answer a pair."""

    def send(jar: object, val: object) -> object:
        pair = to_python(getattr(jar, name)(to_poop(val)))
        if isinstance(pair, tuple) and len(pair) == 2:
            return pair
        raise mirrors.TypeError(
            f"#{name} must answer a tuple of the value and its text"
        )

    return send


_HOOKS = {name: _coded(name) for name in ("value_decode", "value_encode")}


class BaseCookie(Object, name="BaseCookie"):
    """A jar of cookies, read from a header or built one key at a time."""

    __slots__ = ("_native",)

    _native: http.cookies.BaseCookie[Any]
    _native_class: type[http.cookies.BaseCookie[Any]] = http.cookies.BaseCookie

    def __init__(self, input: object = None) -> None:  # noqa: A002 — Python's name
        self._native = hooked(type(self)._native_class, self, _HOOKS)()
        if not _is_absent(input):
            self.load(input)

    def load(self, rawdata: object) -> NoneClass:
        native = to_python(rawdata)
        if not isinstance(native, str | dict):
            raise mirrors.TypeError(
                f"#load's rawdata must be a str or a dict, got {_kind(rawdata)}"
            )
        _cookie_answer(self._native.load, native)
        return none

    def at(self, key: Str) -> Morsel:
        name = _a_str(key, "at", "key")
        if name not in self._native:
            raise no_key(self, name)
        return Morsel._of(self._native[name])

    def at_put(self, key: Str, value: object) -> object:
        name = _a_str(key, "at_put", "key")
        native = value._native if isinstance(value, Morsel) else _faithful(value)
        if not isinstance(native, str | http.cookies.Morsel):
            raise mirrors.TypeError(
                f"#at_put's value must be a str or a Morsel, got {_kind(value)}"
            )
        _cookie_answer(self._native.__setitem__, name, native)
        return value

    def get(self, key: Str, default: object = None) -> object:
        name = _a_str(key, "get", "key")
        if name not in self._native:
            return none if _is_absent(default) else default
        return Morsel._of(self._native[name])

    def includes(self, key: Str) -> Boolean:
        return to_boolean(_a_str(key, "includes", "key") in self._native)

    def keys(self) -> List:
        return List(*(Str(k) for k in self._native))

    def values(self) -> List:
        return List(*(Morsel._of(m) for m in self._native.values()))

    def items(self) -> List:
        return List(*(Tuple(Str(k), Morsel._of(m)) for k, m in self._native.items()))

    def len(self) -> Int:
        return Int(len(self._native))

    def value_decode(self, val: Str) -> Tuple:
        real, coded = past(self._native).value_decode(
            _a_str(val, "value_decode", "val")
        )
        return Tuple(to_poop(real), Str(coded))

    def value_encode(self, val: object) -> Tuple:
        raw = _faithful(val)
        real, coded = past(self._native).value_encode(cast("Any", raw))
        return Tuple(to_poop(real), Str(coded))

    def output(
        self, attrs: object = None, header: object = None, sep: object = None
    ) -> Str:
        return Str(
            self._native.output(
                _attrs(attrs, "output"),
                "Set-Cookie:"
                if _is_absent(header)
                else _a_str(header, "output", "header"),
                "\r\n" if _is_absent(sep) else _a_str(sep, "output", "sep"),
            )
        )

    def __str__(self) -> str:
        return str(self._native)


@final
class SimpleCookie(BaseCookie, name="SimpleCookie"):
    """A jar whose values are strings, quoted as a header needs them."""

    __slots__ = ()

    _native_class = http.cookies.SimpleCookie


@final
class CookiesModule(Object, name="Http.cookies"):
    """Python's `http.cookies`, as a class: `Http.cookies.SimpleCookie()`."""

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Http.cookies has no instances — send its classes messages, "
            'as in Http.cookies.SimpleCookie("a=1; b=2")'
        )

    BaseCookie = BaseCookie
    SimpleCookie = SimpleCookie
    Morsel = Morsel
    CookieError = CookieError
