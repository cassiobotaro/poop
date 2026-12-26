"""`Reprlib`, the injected class that mirrors Python's `reprlib` module.

Built as `Pprint` is
(`doc/adr/0162-reprlib-is-an-injected-class-mirroring-part-of-the-reprlib-module.md`):
`repr` is a message of the class, and `Repr` is a POOP type reached through
it, whose limits are attributes assigned as Python's are (ADR 114). A value
is shortened as its Python twin is, so `[1, 2, ...]` reads as the list
prints. `recursive_repr` is sent the method a class answers `repr` with, as
`Functools.lru_cache` is sent a block, and answers the block to keep.
"""

import array
import collections
import reprlib
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_text, an_int
from poop.types._bridge import to_python
from poop.types._field import field
from poop.types._hooked import begun, crossing, past
from poop.types._message import article
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.block import Block
from poop.types.deque import Deque
from poop.types.dict import Dict
from poop.types.int import Int
from poop.types.list import List
from poop.types.meta import PoopMeta, class_side
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass


def _native(value: object, memo: dict[int, object] | None = None) -> object:
    """`value` as its Python twin, which `reprlib` knows how to shorten.

    Walked as `deepcopy` walks, with a memo, so a list that holds itself
    becomes a Python list that holds itself, which `reprlib` shortens.
    """
    memo = {} if memo is None else memo
    if id(value) in memo:
        return memo[id(value)]
    if isinstance(value, (List, Deque)):
        native: list[object] | collections.deque[object] = (
            [] if isinstance(value, List) else collections.deque()
        )
        memo[id(value)] = native
        native.extend(_native(item, memo) for item in value)
        return native
    if isinstance(value, Dict):
        mapping: dict[object, object] = {}
        memo[id(value)] = mapping
        for key, item in value._data.items():
            mapping[to_python(key)] = _native(item, memo)
        return mapping
    if isinstance(value, Tuple):
        return tuple(_native(item, memo) for item in value)
    return to_python(value)


def _shortened(fn: Callable[..., str], value: object, *args: object) -> Str:
    return Str(fn(_native(value), *args))


def _of_a_type(name: str, kind: type = object) -> Callable[[Repr, object, Int], Str]:
    """`repr_list` and its siblings: a value of one type, shortened to `level`."""

    def shorten(self: Repr, x: object, level: Int) -> Str:
        if not isinstance(_native(x), kind):
            raise mirrors.TypeError(
                f"#{name} expects {article(kind.__name__)}, "
                f"got {article(type(x).__name__)}"
            )
        fn = getattr(past(self._native), name)
        return _shortened(fn, x, an_int(level, name, "level"))

    shorten.__name__ = name
    return shorten


# `repr` shortens at the deepest level, by the type of each value it meets.
_HOOKS = {"repr1": crossing("repr1")}


def _written(kind: type) -> dict[str, Callable[..., object]]:
    """The `repr_` messages the program's class writes, for any type's name."""
    return {
        name: crossing(name)
        for klass in kind.__mro__
        if klass.__module__ == "__main__"
        for name in vars(klass)
        if name.startswith("repr_")
    }


@final
class Repr(Object, name="Repr"):
    """A set of limits for shortening a value: `Reprlib.Repr(maxlist=3)`.

    Each limit is an attribute, read and assigned as Python's are; `repr`
    answers the shortened text, and `repr1` the same at a given depth.
    """

    __slots__ = ("_native",)

    _native: reprlib.Repr

    def __init__(self, **limits: object) -> None:
        begun(self, reprlib.Repr, _HOOKS | _written(type(self)))()
        for name, value in limits.items():
            if name not in _LIMITS:
                raise mirrors.TypeError(f"#Repr has no limit named {name!r}")
            setattr(self, name, value)

    def repr(self, x: object) -> Str:
        return _shortened(past(self._native).repr, x)

    def repr1(self, x: object, level: Int | int) -> Str:
        return _shortened(past(self._native).repr1, x, an_int(level, "repr1", "level"))

    # How a value of each type is shortened, which a program overrides, beside a
    # `repr_` of a type of its own (`repr_Point`).
    repr_tuple = _of_a_type("repr_tuple", tuple)
    repr_list = _of_a_type("repr_list", list)
    repr_array = _of_a_type("repr_array", array.array)
    repr_set = _of_a_type("repr_set", set)
    repr_frozenset = _of_a_type("repr_frozenset", frozenset)
    repr_deque = _of_a_type("repr_deque", collections.deque)
    repr_dict = _of_a_type("repr_dict", dict)
    repr_str = _of_a_type("repr_str", str)
    repr_int = _of_a_type("repr_int", int)
    repr_instance = _of_a_type("repr_instance")

    maxlevel = field("Repr", "maxlevel", "int")
    maxtuple = field("Repr", "maxtuple", "int")
    maxlist = field("Repr", "maxlist", "int")
    maxarray = field("Repr", "maxarray", "int")
    maxdict = field("Repr", "maxdict", "int")
    maxset = field("Repr", "maxset", "int")
    maxfrozenset = field("Repr", "maxfrozenset", "int")
    maxdeque = field("Repr", "maxdeque", "int")
    maxstring = field("Repr", "maxstring", "int")
    maxlong = field("Repr", "maxlong", "int")
    maxother = field("Repr", "maxother", "int")
    fillvalue = field("Repr", "fillvalue", "str")

    @property
    def indent(self) -> Int | Str | NoneClass:
        native = self._native.indent
        if native is None:
            return none
        return Str(native) if isinstance(native, str) else Int(native)

    @indent.setter
    def indent(self, value: object) -> None:
        if _is_absent(value):
            self._native.indent = None
            return
        raw = _faithful(value)
        if isinstance(raw, str):
            self._native.indent = a_text(value, "Repr", "indent", "")
        elif isinstance(raw, int) and not isinstance(raw, bool):
            self._native.indent = raw
        else:
            raise mirrors.TypeError(
                "#Repr's indent must be an int, a str or none, "
                f"got {article(type(value).__name__)}"
            )

    def __str__(self) -> str:
        return "<Repr>"


_LIMITS = frozenset(
    {
        "maxlevel",
        "maxtuple",
        "maxlist",
        "maxarray",
        "maxdict",
        "maxset",
        "maxfrozenset",
        "maxdeque",
        "maxstring",
        "maxlong",
        "maxother",
        "fillvalue",
        "indent",
    }
)


class _ReprlibMeta(PoopMeta):
    """`Reprlib`'s metaclass: `repr` is its function.

    Every class answers `repr()` with its own name, class-side (ADR 37), and a
    class-side message is found before the class's own entry, as
    `Operator.not_` is (ADR 123). `reprlib.repr(x)` takes a value, so on
    `Reprlib` it answers about the value instead.
    """

    @class_side
    def repr(cls, x: object, /) -> Str:  # noqa: N805  # ty: ignore[incompatible-attribute-override] — takes the value, as `reprlib`'s does
        return _shortened(reprlib.repr, x)


@final
class Reprlib(Object, metaclass=_ReprlibMeta, name="Reprlib"):
    """Python's `reprlib`, as a class: `Reprlib.repr(xs)`.

    Every name in Python 3.15's `reprlib.__all__`; `recursive_repr` answers a
    block the program sends its `repr` method to. `tests/test_types/test_reprlib.py` holds the class to the rest,
    so a name a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    Repr = Repr

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Reprlib has no instances — send its functions to the class, "
            "as in Reprlib.repr(xs)"
        )

    @staticmethod
    def recursive_repr(fillvalue: object = "...") -> Block[..., object]:
        fill = Str(a_text(fillvalue, "recursive_repr", "fillvalue", ""))

        def decorate(user_function: object) -> Block[..., object]:
            fn = (
                user_function._fn if isinstance(user_function, Block) else user_function
            )
            if not callable(fn) or isinstance(fn, type):
                raise mirrors.TypeError(
                    "#recursive_repr's block expects a method, "
                    f"got {article(type(user_function).__name__)}"
                )
            return Block(reprlib.recursive_repr(cast("str", fill))(cast("Any", fn)))

        return Block(decorate)
