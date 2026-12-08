"""The two directions between a POOP value and the Python value it wraps.

One registered function per type, dispatched on the argument's class, rather
than two `isinstance` ladders, which would depend on rung order in a way nothing
states — `bool` has to be tested before `int`, being a subclass — and need a new
wrapper slotted in at the right height of both. Dispatch follows the MRO, so the
most specific registration wins without anyone ordering it, and each type's two
halves sit next to each other.

Anything unregistered passes through unchanged in both directions.

`to_python` crosses *out* of the language, so `object` is its honest answer
and nothing in `poop/` reads a member of its containers back. `to_poop`
crosses *in*, and its callers depend on the answer — `Int.__pow__` is
declared `Int | Float | Complex` on its strength — so it is a public function
declared over a private dispatcher, one overload per registered native:
`singledispatch` cannot say "an `int` answers an `Int`", and the overloads can.

The container overloads take `Any` parameters on purpose. `dict`, `list`,
`set` and `frozendict` are invariant in their type parameters, so an overload
over `dict[object, object]` would match no `dict[int, int]` a caller can hold:
every typed container would fall through to the `object -> object` overload and
need a `cast` (`Str.maketrans` is one such caller). The classes stay
concrete because the dispatcher converts exactly those — a `Mapping` or a
`Sequence` would promise a `List` for a `str` or a `range` it never builds.
`tests/test_bridge_types.py` holds the `assert_type`s that keep this true.
"""

import datetime as dt
import decimal
import fractions
import zoneinfo
from functools import singledispatch
from typing import Any, overload

from poop.types.boolean import Boolean, to_boolean
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.complex import Complex
from poop.types.datetime_ import _Temporal, to_poop_temporal
from poop.types.decimal_ import Decimal
from poop.types.dict import Dict
from poop.types.float import Float
from poop.types.fraction import Fraction
from poop.types.frozen_dict import FrozenDict
from poop.types.frozen_set import FrozenSet
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import NoneClass, none
from poop.types.sentinel import Sentinel
from poop.types.set import Set
from poop.types.string import Str
from poop.types.tuple import Tuple


@singledispatch
def to_python(obj: object) -> object:
    return obj


@singledispatch
def _to_poop(value: object) -> object:
    return value


# `bool` before `int` and `int` before `float`, as the natives nest: an
# argument matches the first overload that takes it.
@overload
def to_poop(value: None) -> NoneClass: ...
@overload
def to_poop(value: bool) -> Boolean: ...
@overload
def to_poop(value: int) -> Int: ...
@overload
def to_poop(value: float) -> Float: ...
@overload
def to_poop(value: complex) -> Complex: ...
@overload
def to_poop(value: decimal.Decimal) -> Decimal: ...
@overload
def to_poop(value: fractions.Fraction) -> Fraction: ...
@overload
def to_poop(value: str) -> Str: ...
@overload
def to_poop(value: bytes) -> Bytes: ...
@overload
def to_poop(value: bytearray) -> ByteArray: ...
@overload
def to_poop(value: list[Any]) -> List: ...
@overload
def to_poop(value: tuple[Any, ...]) -> Tuple: ...
@overload
def to_poop(value: dict[Any, Any]) -> Dict: ...
@overload
def to_poop(value: frozendict[Any, Any]) -> FrozenDict: ...
@overload
def to_poop(value: set[Any]) -> Set: ...
@overload
def to_poop(value: frozenset[Any]) -> FrozenSet: ...
@overload
def to_poop(value: sentinel) -> Sentinel: ...
@overload
def to_poop(value: object) -> object: ...
def to_poop(value: object) -> object:
    return _to_poop(value)


@to_python.register
def _(obj: NoneClass) -> None:  # noqa: ARG001 — dispatch on the type alone
    return None


@_to_poop.register
def _(value: None) -> NoneClass:  # noqa: ARG001 — dispatch on the type alone
    return none


@to_python.register
def _(obj: Boolean) -> bool:
    return bool(obj)


@_to_poop.register
def _(value: bool) -> Boolean:
    return to_boolean(value)


# `Complex` belongs with the other scalar rungs: left wrapped it would reach
# `str.format` as a POOP object, and `object.__format__` refuses every non-empty
# spec — so `"{:.2f}".format(complex(1, 2))` would fail where CPython answers
# `1.00+2.00j`, naming `complex.__format__` on the way out.
@to_python.register(Int)
@to_python.register(Float)
@to_python.register(Complex)
@to_python.register(Decimal)
@to_python.register(Fraction)
@to_python.register(Str)
@to_python.register(Bytes)
def _(
    obj: Int | Float | Complex | Decimal | Fraction | Str | Bytes,
) -> object:
    return obj._value


@_to_poop.register
def _(value: decimal.Decimal) -> Decimal:
    return Decimal(value)


@_to_poop.register
def _(value: fractions.Fraction) -> Fraction:
    return Fraction(value)


@_to_poop.register
def _(value: int) -> Int:
    return Int(value)


@_to_poop.register
def _(value: float) -> Float:
    return Float(value)


@_to_poop.register
def _(value: complex) -> Complex:
    return Complex(value)


@_to_poop.register
def _(value: str) -> Str:
    return Str(value)


@_to_poop.register
def _(value: bytes) -> Bytes:
    return Bytes(value)


@to_python.register
def _(obj: ByteArray) -> bytearray:
    return bytearray(obj._value)


@_to_poop.register
def _(value: bytearray) -> ByteArray:
    return ByteArray(value)


@to_python.register
def _(obj: List) -> list[object]:
    return [to_python(item) for item in obj._items]


@_to_poop.register
def _(value: list) -> List:
    return List(*(to_poop(v) for v in value))


@to_python.register
def _(obj: Tuple) -> tuple[object, ...]:
    return tuple(to_python(item) for item in obj._items)


@_to_poop.register
def _(value: tuple) -> Tuple:
    return Tuple(*(to_poop(v) for v in value))


@to_python.register
def _(obj: Dict) -> dict[object, object]:
    return {to_python(k): to_python(v) for k, v in obj._data.items()}


@_to_poop.register
def _(value: dict) -> Dict:
    return Dict._wrapping({to_poop(k): to_poop(v) for k, v in value.items()})


@to_python.register
def _(obj: FrozenDict) -> frozendict[object, object]:
    return frozendict({to_python(k): to_python(v) for k, v in obj._data.items()})


@_to_poop.register
def _(value: frozendict) -> FrozenDict:
    return FrozenDict._wrapping({to_poop(k): to_poop(v) for k, v in value.items()})


@to_python.register
def _(obj: Set) -> set[object]:
    return {to_python(item) for item in obj._data}


@_to_poop.register
def _(value: set) -> Set:
    return Set(*(to_poop(v) for v in value))


@to_python.register
def _(obj: FrozenSet) -> frozenset[object]:
    return frozenset(to_python(item) for item in obj._data)


@_to_poop.register
def _(value: frozenset) -> FrozenSet:
    return FrozenSet(*(to_poop(v) for v in value))


@to_python.register
def _(obj: Sentinel) -> sentinel:
    return sentinel(str(obj._name), repr=str(obj._repr))


@_to_poop.register
def _(value: sentinel) -> Sentinel:
    # A native sentinel exposes nothing but its repr, which is its name unless
    # one was given — so the repr is the name here.
    return Sentinel(Str(repr(value)))


# The five `datetime` values and a `ZoneInfo` cross as their natives, and back as the wrappers
# `to_poop_temporal` picks, `datetime` before `date`.
@to_python.register
def _(obj: _Temporal) -> object:
    return obj._value


@_to_poop.register(dt.date)
@_to_poop.register(dt.time)
@_to_poop.register(dt.timedelta)
@_to_poop.register(dt.timezone)
@_to_poop.register(zoneinfo.ZoneInfo)
def _(value: object) -> object:
    return to_poop_temporal(value)
