"""`Fraction`, Python's `fractions.Fraction`: an exact rational number.

The `fractions` module holds one public name, so the injected class is the
whole module (`doc/adr/0098-fraction-is-the-fractions-type.md`):
`Fraction(3, 4)`, `Fraction("0.75")`, `Fraction.from_float(0.5)`. A value
answers the methods of Python's `Fraction` as messages (`numerator()`,
`limit_denominator(…)`), plus the builtins it has a slot for. It mixes with
the numeric tower as CPython's does: with an `int` or a `bool` it answers a
`Fraction`, with a `float` a `float`, with a `complex` a `complex`; a
`Decimal` operand is refused.
"""

import fractions
import operator
from enum import EnumType
from typing import TYPE_CHECKING, Any, ClassVar, Final, cast

from poop.types import mirrors
from poop.types._alias import wrapped_instance
from poop.types._argument import an_int
from poop.types._message import answered, article
from poop.types._numeric_compare import _NumericCompareMixin
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._reflected import answers_itself, exchanged
from poop.types._unequal import programs_own
from poop.types._unwrap import _is_absent
from poop.types._value_first import _ValueFirst
from poop.types.boolean import Boolean, to_boolean
from poop.types.int import Int
from poop.types.object import Object
from poop.types.string import Str

# circular: _bridge imports fraction
lazy from poop.types._bridge import to_poop, to_python
lazy from poop.types.complex import Complex
lazy from poop.types.decimal_ import Decimal
lazy from poop.types.float import Float
lazy from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import NotImplementedType

    from poop.types.none import NoneClass

    type Rational = Fraction | Int | Boolean


_ROUNDING: Final = (operator.floordiv, operator.mod, divmod)


def _rational(value: object) -> int | fractions.Fraction | None:
    """The native rational behind an `int`, a `bool` or a `Fraction`."""
    if isinstance(value, Fraction):
        return value._value
    if isinstance(value, Boolean):
        return int(bool(value))
    if isinstance(value, Int):
        return value._value
    return None


def _ratio(value: object) -> _Ratio | None:
    """A program's object that answers `as_integer_ratio`, as Python 3.14 takes it."""
    if not programs_own(type(value), "as_integer_ratio"):
        return None
    return _Ratio(cast("Any", value).as_integer_ratio())


class _Ratio:
    """What `fractions.Fraction` asks of a number it does not know."""

    __slots__ = ("_pair",)

    def __init__(self, pair: object) -> None:
        items = getattr(pair, "_items", None)
        natives = tuple(map(_rational, items or ()))
        if len(natives) != 2 or None in natives:
            raise mirrors.TypeError(
                "#as_integer_ratio must answer a tuple of two ints, "
                f"got {article(type(pair).__name__)}"
            )
        self._pair = natives

    def as_integer_ratio(self) -> tuple[object, ...]:
        return self._pair


def _operand(value: object) -> int | float | complex | fractions.Fraction | None:
    """The native operand of an operator, or `None` where CPython declines one.

    A `Decimal` is declined, as `Fraction(1) + Decimal(1)` is in Python.
    """
    rational = _rational(value)
    if rational is not None:
        return rational
    if isinstance(value, (Float, Complex)):
        return value._value
    return None


def _answer[R](fn: Callable[..., R], *args: object) -> R:
    try:
        return fn(*args)
    except ZeroDivisionError as caught:
        reraise_programs_own(caught)
        raise mirrors.ZeroDivisionError("division by zero") from None
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


def _from_text(text: str) -> fractions.Fraction:
    try:
        return fractions.Fraction(text)
    except ValueError as exc:
        # `Invalid literal for Fraction: 'abc'`, reworded as `int` and
        # `float` word their own text.
        reraise_programs_own(exc)
        raise mirrors.ValueError(f"{text!r} is not a valid Fraction") from None
    except ZeroDivisionError as exc:
        reraise_programs_own(exc)
        raise mirrors.ZeroDivisionError(
            "a Fraction's denominator cannot be zero"
        ) from None


def _native(numerator: object, denominator: object) -> fractions.Fraction:
    """What `Fraction(numerator, denominator)` builds from POOP values."""
    if _is_absent(denominator):
        if isinstance(numerator, Str):
            return _from_text(numerator._value)
        if isinstance(numerator, (Decimal, Float)):
            return _answer(fractions.Fraction, to_python(numerator))
        rational = _rational(numerator)
        if rational is None and (own := _ratio(numerator)) is not None:
            return _answer(fractions.Fraction, own)
        if rational is None:
            raise mirrors.TypeError(
                f"cannot convert {type(numerator).__name__} to Fraction"
            )
        return fractions.Fraction(rational)
    top, bottom = _rational(numerator), _rational(denominator)
    if top is None or bottom is None:
        wrong = numerator if top is None else denominator
        raise mirrors.TypeError(
            "a Fraction's numerator and denominator must be ints or Fractions, "
            f"got {article(type(wrong).__name__)}"
        )
    if bottom == 0:
        raise mirrors.ZeroDivisionError("a Fraction's denominator cannot be zero")
    return fractions.Fraction(top, bottom)


def _made(cls: type[Fraction], native: fractions.Fraction) -> Fraction:
    """`native` as a `cls`, past the `__init__` a program's class writes.

    Python's three constructors fill in the fraction without calling it, where
    a `Decimal`'s call the class.
    """
    if not programs_own(cls, "__init__") or isinstance(cls, EnumType):
        return wrapped_instance(cls, native)
    made = object.__new__(cls)
    made._value = native
    return made


class Fraction(_NumericCompareMixin, _ValueFirst, Object, name="Fraction"):
    """Python's `Fraction`: `Fraction(3, 4)`, an exact rational number."""

    __slots__ = ("_value",)

    def __init__(self, numerator: object = None, denominator: object = None) -> None:
        if isinstance(numerator, fractions.Fraction):
            self._value = numerator
            return
        if _is_absent(numerator):
            numerator = Int(0)
        self._value = _native(numerator, denominator)

    @classmethod
    def from_float(cls, f: object) -> Fraction:
        return _made(
            cls, _answer(fractions.Fraction.from_float, _a_real(f, "from_float"))
        )

    @classmethod
    def from_decimal(cls, dec: object) -> Fraction:
        if isinstance(dec, Decimal):
            native: object = dec._value
        else:
            native = _rational(dec)
        if native is None:
            raise mirrors.TypeError(
                f"#from_decimal expects a Decimal or an int, "
                f"got {article(type(dec).__name__)}"
            )
        return _made(cls, _answer(fractions.Fraction.from_decimal, native))

    @classmethod
    def from_number(cls, number: object) -> Fraction:
        native = _rational(number)
        if native is None and isinstance(number, (Float, Decimal)):
            native = to_python(number)
        if native is None:
            native = _ratio(number)
        if native is None:
            raise mirrors.TypeError(
                f"#from_number expects a number, got {article(type(number).__name__)}"
            )
        return _made(cls, _answer(fractions.Fraction.from_number, native))

    @property
    def numerator(self) -> Int:
        return Int(self._value.numerator)

    @property
    def denominator(self) -> Int:
        return Int(self._value.denominator)

    def as_integer_ratio(self) -> Tuple:
        n, d = self._value.as_integer_ratio()
        return Tuple(Int(n), Int(d))

    def conjugate(self) -> Fraction:
        # A `Fraction` and nothing more, as Python answers one.
        return Fraction(self._value)

    @property
    def real(self) -> Fraction:
        return Fraction(self._value)

    @property
    def imag(self) -> Int:
        return Int(0)

    def is_integer(self) -> Boolean:
        return to_boolean(self._value.is_integer())

    def limit_denominator(self, max_denominator: Int | None = None) -> Fraction:
        bound = an_int(max_denominator, "limit_denominator", "max_denominator", 1000000)
        return Fraction(_answer(self._value.limit_denominator, bound))

    # The builtins a `Fraction` has a slot for, as messages.

    def negated(self) -> Fraction:
        return self.__neg__()

    def positive(self) -> Fraction:
        return Fraction(+self._value)

    def abs(self) -> Fraction:
        return self.__abs__()

    def round(self, ndigits: Int | NoneClass | None = None) -> Int | Fraction:
        if _is_absent(ndigits):
            return Int(round(self._value))
        return Fraction(round(self._value, an_int(ndigits, "round", "ndigits")))

    __round__ = round

    def floor(self) -> Int:
        return Int(self._value.__floor__())

    __floor__ = floor

    def ceil(self) -> Int:
        return Int(self._value.__ceil__())

    __ceil__ = ceil

    def trunc(self) -> Int:
        return Int(self._value.__trunc__())

    __trunc__ = trunc

    def pow(self, exp: object, mod: object = None) -> object:
        if not _is_absent(mod):
            raise mirrors.TypeError(
                "pow's modulus is only defined when both operands are ints"
            )
        return answered(exchanged(self, exp, "pow"), "Fraction", "pow", exp)

    def divmod(self, other: object) -> Tuple:
        return answered(exchanged(self, other, "divmod"), "Fraction", "divmod", other)

    # The operators.

    def _arith(
        self,
        other: object,
        op: Callable[[Any, Any], object],
        *,
        reflected: bool = False,
    ) -> object:
        v = _operand(other)
        if v is None:
            return NotImplemented
        if (
            not reflected
            and isinstance(other, (Float, Complex))
            and answers_itself(other, op)
        ):
            # Python hands a `float` or a `complex` the fraction as a `float`,
            # and a `complex` has no answer to the operators that round.
            if isinstance(other, Complex) and op in _ROUNDING:
                return NotImplemented
            return op(Float(float(self._value)), other)
        args = (v, self._value) if reflected else (self._value, v)
        return to_poop(_answer(op, *args))

    def __add__(self, other: object) -> object:
        return self._arith(other, operator.add)

    def __radd__(self, other: object) -> object:
        return self._arith(other, operator.add, reflected=True)

    def __sub__(self, other: object) -> object:
        return self._arith(other, operator.sub)

    def __rsub__(self, other: object) -> object:
        return self._arith(other, operator.sub, reflected=True)

    def __mul__(self, other: object) -> object:
        return self._arith(other, operator.mul)

    def __rmul__(self, other: object) -> object:
        return self._arith(other, operator.mul, reflected=True)

    def __truediv__(self, other: object) -> object:
        return self._arith(other, operator.truediv)

    def __rtruediv__(self, other: object) -> object:
        return self._arith(other, operator.truediv, reflected=True)

    def __floordiv__(self, other: object) -> object:
        return self._arith(other, operator.floordiv)

    def __rfloordiv__(self, other: object) -> object:
        return self._arith(other, operator.floordiv, reflected=True)

    def __mod__(self, other: object) -> object:
        return self._arith(other, operator.mod)

    def __rmod__(self, other: object) -> object:
        return self._arith(other, operator.mod, reflected=True)

    def __pow__(self, other: object) -> object:
        return self._arith(other, operator.pow)

    def __rpow__(self, other: object, modulus: object = None) -> object:
        if not _is_absent(modulus):
            return NotImplemented
        if isinstance(other, Decimal) and self._value.denominator == 1:
            # A power with no fraction to it is taken as the `int` it is.
            return other ** to_poop(self._value.numerator)
        return self._arith(other, operator.pow, reflected=True)

    def __divmod__(self, other: object) -> Tuple | NotImplementedType:
        return cast("Tuple | NotImplementedType", self._arith(other, divmod))

    def __rdivmod__(self, other: object) -> Tuple | NotImplementedType:
        return cast(
            "Tuple | NotImplementedType", self._arith(other, divmod, reflected=True)
        )

    def __neg__(self) -> Fraction:
        return Fraction(-self._value)

    def __abs__(self) -> Fraction:
        return Fraction(abs(self._value))

    # Ordering and equality across the numeric tower live in
    # `_NumericCompareMixin`: CPython compares a `Fraction` exactly with an
    # `int`, a `bool`, a `float` and a `Decimal`.
    _rank: ClassVar[int] = 2

    def _order_value(self) -> int | float:
        return cast("float", self._value)

    def __hash__(self) -> int:
        return hash(self._value)

    def __bool__(self) -> bool:
        return bool(self._value)

    def __int__(self) -> int:
        return int(self._value)

    def __float__(self) -> float:
        return float(self._value)

    def __str__(self) -> str:
        return str(self._value)

    def __repr__(self) -> str:
        value = self._value
        return f"{type(self).__name__}({value.numerator}, {value.denominator})"


def _a_real(value: object, selector: str) -> int | float:
    raw = _rational(value)
    if isinstance(raw, int):
        return raw
    if isinstance(value, Float):
        return value._value
    raise mirrors.TypeError(
        f"#{selector} expects a float or an int, got {article(type(value).__name__)}"
    )
