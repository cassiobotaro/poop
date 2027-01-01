"""A value as Python's template engines format it.

An engine formats a value, reads `{0.name}` and `{0[key]}` off it and prints
it for `%s`. Most POOP values cross to Python's own first. One that a
program's class changes cannot: its `__str__` or `__format__` would be passed
over, and its `__getitem__` handed a native key. That one crosses as a `Field`
(`doc/adr/0307-a-program-s-copy-and-template-hooks-are-handed-poop-values.md`).
"""

import builtins
import decimal
import enum
import fractions
import operator
from functools import cache
from typing import Any, cast

from poop.types._conversion import asked_for_bytes, slot_value
from poop.types._sentinel import MISSING
from poop.types._unequal import programs_own
lazy from poop.types import mirrors
lazy from poop.types._bridge import to_poop, to_python
lazy from poop.types._lookup import Lookup, is_lookup
lazy from poop.types._raw import BUFFERS, _faithful
lazy from poop.types.datetime_ import _Temporal
lazy from poop.types.deque import Deque
lazy from poop.types.dict import Dict
lazy from poop.types.float import Float
lazy from poop.types.frozen_dict import FrozenDict
lazy from poop.types.frozen_set import FrozenSet
lazy from poop.types.int import Int
lazy from poop.types.list import List
lazy from poop.types.object import Object
lazy from poop.types.set import Set
lazy from poop.types.string import Str
lazy from poop.types.tuple import Tuple

# What a program's class can write that reads its value another way.
_READ_BY_AN_ENGINE = (
    "__format__",
    "__getitem__",
    "__int__",
    "__float__",
    "__index__",
    "__bytes__",
)
_SCALARS = frozenset({int, str, float, bytes})


class _Whole:
    """`value`, printed and formatted by a template engine, never indexed."""

    __slots__ = ("_native", "_value")

    def __init__(self, value: object, native: object) -> None:
        self._value = value
        self._native = native

    def __str__(self) -> str:
        return str(self._value)

    def __repr__(self) -> str:
        return repr(self._value)

    def __format__(self, spec: str) -> str:
        if programs_own(type(self._value), "__format__") or self._native is self._value:
            return builtins.format(self._value, spec)
        # Python's own `__format__` prints the object for an empty spec, so a
        # `__str__` written below it is read; a spec formats the value. A
        # `Decimal`'s and a `Fraction`'s format the number for any spec.
        numbers = (decimal.Decimal, fractions.Fraction)
        if spec or isinstance(self._native, numbers):
            return builtins.format(self._native, spec)
        return str(self._value)

    def __getattr__(self, name: str) -> object:
        return as_field(builtins.getattr(self._value, name))

    # `%d`, `%x` and `%f` read a number.

    def __index__(self) -> int:
        if not isinstance(self._native, int):
            own = slot_value(self._value, "__index__")
            if own is not MISSING:
                return own
        return operator.index(cast("Any", self._native))

    def __int__(self) -> int:
        # Python prints an `int` as it is and asks anything else.
        if not isinstance(self._native, int):
            own = slot_value(self._value, "__int__", "__index__")
            if own is not MISSING:
                return own
            # A number of any kind, and a `UUID` or an address, which count as one.
            if hasattr(type(self._native), "__int__"):
                return int(cast("Any", self._native))
        return operator.index(cast("Any", self._native))

    def __float__(self) -> float:
        if not isinstance(self._native, float):
            own = slot_value(self._value, "__float__", "__index__")
            if own is not MISSING:
                return float(own)
        if isinstance(self._native, (str, bytes, bytearray)):
            # `float` would parse the text, which `%f` refuses.
            raise mirrors.TypeError("a text is not a number")
        return float(cast("Any", self._native))


class Field(_Whole):
    """`value`, answering what a template engine asks of it."""

    __slots__ = ()

    def __getitem__(self, key: object) -> object:
        if is_lookup(self._value):
            return as_field(Lookup(self._value, as_field).read(to_poop(key)))
        return as_field(cast("Any", self._value).at(to_poop(key)))


class _Scalar:
    """A native scalar that prints as `_value`, and has its attributes.

    `%c`, `%*d` and a `%` with nothing to fill take only Python's own kind, or
    a subclass of it, so what stands for an `IntEnum` member is an `int`.
    """

    _value: object

    def __str__(self) -> str:
        return str(self._value)

    def __repr__(self) -> str:
        return repr(self._value)

    def __getattr__(self, name: str) -> object:
        return as_field(builtins.getattr(self._value, name))


@cache
def _scalar_kind(native: type, name: str) -> type:
    return type(name, (_Scalar, native), {"__module__": "builtins"})


def _scalar(value: object, native: object) -> object:
    made = _scalar_kind(type(native), type(value).__name__)(native)
    made._value = value
    return made


def _bytes(whole: _Whole) -> bytes:
    # Python copies what is bytes already and asks anything else.
    if isinstance(whole._native, BUFFERS):
        return bytes(whole._native)
    return asked_for_bytes(whole._value)


@cache
def _named(kind: type[_Whole], name: str, *, has_bytes: bool) -> type[_Whole]:
    """`kind` under the name of what it stands for, which CPython's refusals print.

    `%b` takes any object with a `__bytes__`, so only a class that stands for
    one holds it.
    """
    body: dict[str, object] = {"__slots__": (), "__module__": "builtins"}
    if has_bytes:
        body["__bytes__"] = _bytes
    return type(name, (kind,), body)


def _standing_for(kind: type[_Whole], value: object, native: object) -> _Whole:
    has_bytes = isinstance(native, BUFFERS) or hasattr(type(value), "__bytes__")
    return _named(kind, type(value).__name__, has_bytes=has_bytes)(value, native)


def _field(value: object, native: object) -> _Whole:
    return _standing_for(Field, value, native)


def _standing_in(value: object, native: object) -> object:
    """What prints as `value` and formats as `native`, the value it wraps."""
    kind = type(value)
    changed = kind.__module__ == "__main__" or isinstance(value, enum.Enum)
    if not changed and not isinstance(value, _Temporal):
        return native
    # The native value has neither the attributes nor the `repr` of a member or
    # of a program's subclass, and a `Date`'s names the module, `datetime.date`.
    if type(native) in _SCALARS and not any(
        programs_own(kind, slot) for slot in _READ_BY_AN_ENGINE
    ):
        return _scalar(value, native)
    return _field(value, native)


def as_field(value: object) -> object:
    """`value` as a template engine reads it: Python's own, or a `Field`."""
    kind = type(value)
    if kind is Str or kind is Int or kind is Float:
        # What most templates hold, and never a program's class.
        return cast("Any", value)._value
    if isinstance(value, (List, Tuple, Dict, FrozenDict, Set, FrozenSet)):
        # A collection prints itself. Converted, a `Counter` or a named tuple
        # would lose its name, a `Date` in it would print as `datetime.date`,
        # and one that holds itself would never end.
        return _field(value, value)
    native = value._asking() if isinstance(value, _Temporal) else to_python(value)
    if not isinstance(value, Object):
        return native
    if native is value:
        # A program's subclass of a scalar crosses as itself; what it wraps
        # is what a spec formats.
        return _field(value, _faithful(value))
    return _standing_in(value, native)


def as_fields(values: object) -> object:
    """What `%` fills its template with: a `tuple` of fields, or one."""
    if isinstance(values, Tuple):
        return tuple(as_field(value) for value in values._items)
    field = as_field(values)
    if isinstance(field, Field) and not _indexed(field):
        # `%` takes a lone value it could index for a mapping, which a template
        # may leave unread; any other value has to be used.
        return _standing_for(_Whole, field._value, field._native)
    return field


def _indexed(field: Field) -> bool:
    native = field._native
    if isinstance(field._value, Deque):
        # Python reads one by index through a slot `%` does not look at.
        return False
    return (
        isinstance(field._value, List)
        or is_lookup(field._value)
        # Read off the classes: an enum's metaclass indexes the class, and
        # `hasattr` would find that for its members.
        or (
            any("__getitem__" in vars(cls) for cls in type(native).__mro__)
            and not isinstance(native, str)
        )
    )
