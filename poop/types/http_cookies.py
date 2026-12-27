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
from poop.types._argument import counted_as
from poop.types._at import no_key, nothing_to_remove
from poop.types._bridge import to_poop, to_python
from poop.types._hooked import begun, crossing, past, stands_for
from poop.types._keyed import _DictMixin
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._taken import entered, walked
from poop.types._unequal import unequal
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.dict import Dict
from poop.types.http_errors import CookieError
from poop.types.int import Int
from poop.types.list import List
from poop.types.mapping_proxy import entries_of
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple
from poop.types.urllib_request import _a_str, _kind

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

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
    names = walked(value)
    if names is not None:
        native = [_faithful(name) for name in names]
        if all(isinstance(name, str) for name in native):
            return native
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


# What a morsel asks itself for: `output` puts the header before `OutputString`,
# which reads its attributes off `items`.
_MORSEL_HOOKS = {name: crossing(name) for name in ("OutputString", "items", "update")}


@final
class Morsel(_DictMixin, Object, name="Morsel"):
    """One cookie: its key, its value, and attributes such as `path` and `expires`."""

    __slots__ = ("_native",)

    _native: http.cookies.Morsel[Any]

    def __init__(self) -> None:
        begun(self, http.cookies.Morsel, _MORSEL_HOOKS)()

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
        return List(*(Tuple(Str(k), to_poop(v)) for k, v in past(self._native).items()))

    def len(self) -> Int:
        return Int(len(self._native))

    def update(self, values: object) -> NoneClass:
        native = entered(values)
        if native is None:
            raise mirrors.TypeError(
                f"#update's values must be a dict, got {_kind(values)}"
            )
        _cookie_answer(past(self._native).update, native)
        return none

    def setdefault(self, key: Str, val: object = None) -> object:
        name = _a_str(key, "setdefault", "key")
        value = None if _is_absent(val) else _attribute_value(val)
        return to_poop(_cookie_answer(self._native.setdefault, name, value))

    def pop(self, key: Str, default: object = MISSING) -> object:
        name = _a_str(key, "pop", "key")
        if name in self._native:
            return to_poop(self._native.pop(name))
        if default is MISSING:
            raise no_key(self, name)
        return default

    def popitem(self) -> Tuple:
        if not self._native:
            raise nothing_to_remove(self)
        key, value = self._native.popitem()
        return Tuple(Str(key), to_poop(value))

    def clear(self) -> NoneClass:
        self._native.clear()
        return none

    def copy(self) -> Morsel:
        return Morsel._of(self._native.copy())

    def output(self, attrs: object = None, header: object = None) -> Str:
        return Str(
            past(self._native).output(
                _attrs(attrs, "output"),
                "Set-Cookie:"
                if _is_absent(header)
                else _a_str(header, "output", "header"),
            )
        )

    def OutputString(self, attrs: object = None) -> Str:
        return Str(past(self._native).OutputString(_attrs(attrs, "OutputString")))

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, Morsel):
            return unequal(other)
        return to_boolean(self._native == other._native)

    # Unhashable, as Python's: a morsel changes after it is made.
    __hash__ = None

    def __repr__(self) -> str:
        return f"<{type(self).__name__}: {self._native.OutputString()}>"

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


def _morsel(native: object) -> Any:  # noqa: ANN401 — a morsel, or a plain value
    """What a jar holds: a morsel, the program's own, or what `update` left."""
    if (own := stands_for(native)) is not None:
        return own
    if isinstance(native, http.cookies.Morsel):
        return Morsel._of(native)
    return to_poop(native)


def _native_morsel(value: object) -> Any:  # noqa: ANN401 — a morsel, or a plain value
    return value._native if isinstance(value, Morsel) else to_python(value)


def _native_morsels(pairs: object) -> list[tuple[object, object]]:
    items = (tuple(pair) for pair in cast("Iterable[Iterable[object]]", pairs))
    return [(to_python(key), _native_morsel(value)) for key, value in items]


# What a jar asks itself for: reading a header looks each cookie up and decodes
# it, a jar made with one loads it, and `output` goes through its `items`.
_HOOKS = {name: _coded(name) for name in ("value_decode", "value_encode")} | {
    "get": crossing("get", _morsel, _native_morsel),
    "items": crossing("items", sent=_native_morsels),
    "load": crossing("load"),
}


class BaseCookie(_DictMixin, Object, name="BaseCookie"):
    """A jar of cookies, read from a header or built one key at a time."""

    __slots__ = ("_native",)

    _native: http.cookies.BaseCookie[Any]
    _native_class: type[http.cookies.BaseCookie[Any]] = http.cookies.BaseCookie

    def __init__(self, input: object = None) -> None:  # noqa: A002 — Python's name
        begun(self, type(self)._native_class, _HOOKS)()
        if not _is_absent(input):
            self.load(input)

    def load(self, rawdata: object) -> NoneClass:
        native = _faithful(rawdata)
        if not isinstance(native, str):
            native = entered(rawdata)
        if native is None:
            raise mirrors.TypeError(
                f"#load's rawdata must be a str or a dict, got {_kind(rawdata)}"
            )
        _cookie_answer(past(self._native).load, native)
        return none

    def at(self, key: Str) -> object:
        name = _a_str(key, "at", "key")
        if name not in self._native:
            raise no_key(self, name)
        return _morsel(self._native[name])

    def at_put(self, key: Str, value: object) -> object:
        name = _a_str(key, "at_put", "key")
        native = value._native if isinstance(value, Morsel) else _faithful(value)
        if not isinstance(native, str | http.cookies.Morsel):
            raise mirrors.TypeError(
                f"#at_put's value must be a str or a Morsel, got {_kind(value)}"
            )
        _cookie_answer(self._native.__setitem__, name, native)
        return value

    def update(self, other: object = None, /, **pairs: object) -> NoneClass:
        """Keep each value as it is, as `dict`'s does: `load` reads a dict's."""
        entries = entries_of(other)
        if entries is None and not _is_absent(other):
            raise mirrors.TypeError(
                f"#update expects a dict or a cookie jar, got {_kind(other)}"
            )
        given = {
            cast("str", to_python(k)): v for k, v in (entries or {}).items()
        } | pairs
        natives = {k: _native_morsel(v) for k, v in given.items()}
        self._native.update(natives)
        return none

    def setdefault(self, key: Str, default: object = None) -> object:
        name = _a_str(key, "setdefault", "key")
        return _morsel(self._native.setdefault(name, _native_morsel(default)))

    def pop(self, key: Str, default: object = MISSING) -> object:
        name = _a_str(key, "pop", "key")
        if name in self._native:
            return _morsel(self._native.pop(name))
        if default is MISSING:
            raise no_key(self, name)
        return default

    def popitem(self) -> Tuple:
        if not self._native:
            raise nothing_to_remove(self)
        key, value = self._native.popitem()
        return Tuple(Str(key), cast("Object", _morsel(value)))

    def clear(self) -> NoneClass:
        self._native.clear()
        return none

    def copy(self) -> Dict:
        """A `dict` of the same morsels, as Python's answers."""
        found = Dict()
        for key, value in past(self._native).items():
            found.at_put(Str(key), cast("Object", _morsel(value)))
        return found

    def get(self, key: Str, default: object = None) -> object:
        name = _a_str(key, "get", "key")
        if name not in self._native:
            return none if _is_absent(default) else default
        return _morsel(self._native[name])

    def includes(self, key: Str) -> Boolean:
        return to_boolean(_a_str(key, "includes", "key") in self._native)

    def keys(self) -> List:
        return List(*(Str(k) for k in self._native))

    def values(self) -> List:
        return List(*(_morsel(m) for m in self._native.values()))

    def items(self) -> List:
        return List(*(Tuple(Str(k), _morsel(m)) for k, m in past(self._native).items()))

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
            past(self._native).output(
                _attrs(attrs, "output"),
                "Set-Cookie:"
                if _is_absent(header)
                else _a_str(header, "output", "header"),
                "\r\n" if _is_absent(sep) else _a_str(sep, "output", "sep"),
            )
        )

    def __str__(self) -> str:
        return str(self._native)

    def __repr__(self) -> str:
        return repr(self._native)


@final
class SimpleCookie(BaseCookie, name="SimpleCookie"):
    """A jar whose values are strings, quoted as a header needs them."""

    __slots__ = ()

    _native_class = http.cookies.SimpleCookie


counted_as(Dict, BaseCookie, Morsel)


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
