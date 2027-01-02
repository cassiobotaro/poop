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
import enum
import reprlib
from functools import partial
from itertools import islice
from typing import TYPE_CHECKING, Any, NamedTuple, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_text, an_int
from poop.types._bridge import to_poop, to_python
from poop.types._field import field
from poop.types._hooked import begun, past
from poop.types._message import article
from poop.types._raw import _faithful
from poop.types._unequal import overrides
from poop.types._unwrap import _is_absent
from poop.types.array_ import Array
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
    from collections.abc import Callable, Collection, Iterable

    from poop.types.none import NoneClass


# The twins made so far, each beside the value it is of, which stays alive as
# long as it does: one for a value at each level it is met at.
type _Memo = dict[tuple[int, int | None], tuple[object, object]]


class _Limits(NamedTuple):
    """How much of a value `reprlib` reads: `None` for all of it."""

    level: int | None
    by: reprlib.Repr

    def under(self) -> _Limits:
        return self if self.level is None else self._replace(level=self.level - 1)

    def cut(self) -> bool:
        """Whether only the fact that a collection holds anything is read."""
        return self.level is not None and self.level <= 0

    def head[T](self, items: Collection[T], most: int) -> Iterable[T]:
        """The items read of a collection shortened to `most`.

        One more than are shown, since that is what adds the `...`, and never
        a single one of several, since a tuple of one prints a comma.
        """
        return items if self.level is None else islice(items, max(most, 1) + 1)


def _native(value: object, memo: _Memo, limits: _Limits) -> object:
    """`value` as what `reprlib` shortens: its Python twin, or itself.

    `reprlib` goes by the name of a value's type, and shortens the `repr` of
    one it has no message for: a program's subclass, an enum's member, a named
    tuple, a `Counter`. Each of those stays the POOP value it is.
    """
    if _shortened_by_its_repr(value):
        memo[id(value), limits.level] = value, value
        return value
    return _twin(value, memo, limits)


def _shortened_by_its_repr(value: object) -> bool:
    kind = type(value)
    return (
        kind.__module__ == "__main__"
        or isinstance(value, enum.Enum)
        or (
            isinstance(value, (List, Deque, Dict, Tuple))
            and kind not in (List, Deque, Dict, Tuple)
        )
    )


def _twin(value: object, memo: _Memo, limits: _Limits) -> object:
    """`value` as its Python twin, even where its class is a subclass.

    Only as deep and as wide as `limits` shows: `reprlib` answers for a long
    list or a deeply nested one without reading the rest of it. The memo lets
    a list that holds itself become a Python list that holds itself where all
    of the value is read.
    """
    at = id(value), limits.level
    if at in memo:
        return memo[at][1]
    if isinstance(value, (List, Deque, Dict, Tuple)) and limits.cut():
        twin = _filled(value)
        memo[at] = value, twin
        return twin
    under = limits.under()
    if isinstance(value, (List, Deque)):
        native: list[object] | collections.deque[object] = (
            [] if isinstance(value, List) else collections.deque()
        )
        memo[at] = value, native
        most = limits.by.maxlist if isinstance(value, List) else limits.by.maxdeque
        native.extend(
            _native(item, memo, under) for item in limits.head(value._items, most)
        )
        return native
    if isinstance(value, Dict):
        mapping: dict[object, object] = {}
        memo[at] = value, mapping
        for key, item in value._data.items():
            mapping[to_python(key)] = _native(item, memo, under)
        return mapping
    twin: object
    if isinstance(value, Tuple):
        items = limits.head(value._items, limits.by.maxtuple)
        twin = tuple(_native(item, memo, under) for item in items)
    elif isinstance(value, Array):
        # It has no twin the bridge crosses to, and `repr_array` shortens it.
        twin = value._value
    else:
        twin = to_python(value)
    memo[at] = value, twin
    return twin


def _filled(value: List | Deque | Dict | Tuple) -> object:
    """A twin that is empty where `value` is, and holds a stand-in where not."""
    if isinstance(value, Dict):
        return dict.fromkeys([None] if value._data else [])
    items = [None] if value._items else []
    if isinstance(value, List):
        return items
    return tuple(items) if isinstance(value, Tuple) else collections.deque(items)


def _of_a_type(name: str, kind: type = object) -> Callable[[Repr, object, Int], Str]:
    """`repr_list` and its siblings: a value of one type, shortened to `level`."""

    def shorten(self: Repr, x: object, level: Int) -> Str:
        if not isinstance(_twin(x, {}, _Limits(0, past(self._native))), kind):
            raise mirrors.TypeError(
                f"#{name} expects {article(kind.__name__)}, "
                f"got {article(type(x).__name__)}"
            )
        return self._shortened(name, x, an_int(level, name, "level"))

    shorten.__name__ = name
    return shorten


def _asked(name: str) -> Callable[..., object]:
    """The hook of a message that shortens a value, handed the program's own."""

    def send(poop: Repr, x: object, level: int) -> object:
        own = poop._seen[id(x)] if id(x) in poop._seen else to_poop(x)
        return to_python(getattr(poop, name)(own, Int(level)))

    return send


# `repr` shortens at the deepest level, by the type of each value it meets.
_HOOKS = {"repr1": _asked("repr1")} | {
    name: _asked(name) for name in vars(reprlib.Repr) if name.startswith("repr_")
}


def _of_a_new_type(poop: Repr, name: str) -> object:
    """A `repr_` message the program set on `poop` for a type of its own.

    Python looks each up by the name of the value's type, and shortens the
    value itself where there is none.
    """
    if name.startswith("repr_") and overrides(poop, name):
        return partial(_asked(name), poop)
    raise AttributeError(name)


def _written(kind: type) -> dict[str, Callable[..., object]]:
    """The `repr_` messages the program's class writes, for any type's name."""
    return {
        name: _asked(name)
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

    __slots__ = ("__weakref__", "_native", "_seen")

    _native: reprlib.Repr

    # The values being shortened, by the identity of their Python twins.
    _seen: dict[int, object]

    def __init__(self, **limits: object) -> None:
        self._seen = {}
        begun(
            self,
            reprlib.Repr,
            _HOOKS | _written(type(self)),
            {"__getattr__": _of_a_new_type},
        )()
        for name, value in limits.items():
            if name not in _LIMITS:
                raise mirrors.TypeError(f"#Repr has no limit named {name!r}")
            setattr(self, name, value)

    def repr(self, x: object) -> Str:
        return self._shortened("repr", x)

    def repr1(self, x: object, level: Int | int) -> Str:
        return self._shortened("repr1", x, an_int(level, "repr1", "level"))

    def _shortened(self, name: str, value: object, *args: object) -> Str:
        memo: _Memo = {}
        # `repr_list` is sent a `list` of any class, and `repr` goes by the class.
        by_kind = name.startswith("repr_") and name != "repr_instance"
        # `repr_instance` reads all of a value, and shortens the text.
        level = args[0] if args else self._native.maxlevel
        limits = _Limits(
            None if name == "repr_instance" else cast("int", level), self._native
        )
        native = (_twin if by_kind else _native)(value, memo, limits)
        outer = self._seen
        self._seen = outer | {id(twin): own for own, twin in memo.values()}
        try:
            return Str(getattr(past(self._native), name)(native, *args))
        finally:
            self._seen = outer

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
        return f"<{type(self).__name__}>"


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
        return Str(
            reprlib.repr(_native(x, {}, _Limits(reprlib.aRepr.maxlevel, reprlib.aRepr)))
        )


def _the_shared_one() -> Repr:
    shared = object.__new__(Repr)
    shared._native = reprlib.aRepr
    shared._seen = {}
    return shared


@final
class Reprlib(Object, metaclass=_ReprlibMeta, name="Reprlib"):
    """Python's `reprlib`, as a class: `Reprlib.repr(xs)`.

    Every name in Python 3.15's `reprlib.__all__`; `recursive_repr` answers a
    block the program sends its `repr` method to. `tests/test_types/test_reprlib.py` holds the class to the rest,
    so a name a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    Repr = Repr
    # The one `Reprlib.repr` shortens by: a limit set on it is that one's.
    aRepr = _the_shared_one()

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
