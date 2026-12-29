"""`Decimal`, Python's `decimal.Decimal` and, on its class side, the `decimal` module.

One injected name stands for both, as a program writes them after `from
decimal import Decimal`: `Decimal("1.10")` is a value, and the module's
constants, contexts and signals are attributes and messages of the class —
`Decimal.ROUND_HALF_UP`, `Decimal.getcontext()`, `Decimal.InvalidOperation`
(`doc/adr/0097-decimal-is-the-decimal-type-and-carries-the-decimal-module.md`).

A value answers the messages Python's `Decimal` answers as methods, under
their names and with their parameters, plus the builtins a `Decimal` has a
slot for (`abs`, `round`, `divmod`, `pow`, `int`, `float`). It mixes with an
`int` and a `bool` in arithmetic and compares with every real number, as
CPython's does; arithmetic with a `float` is refused, as there.
"""

import decimal
import operator
from typing import TYPE_CHECKING, ClassVar, cast

from poop.types import mirrors
from poop.types._alias import wrapped_instance
from poop.types._argument import an_int
from poop.types._message import answered
from poop.types._numeric_compare import _NumericCompareMixin
from poop.types._raised import reraise_programs_own
from poop.types._reflected import exchanged
from poop.types._unwrap import _is_absent
from poop.types._value_first import value_first
from poop.types.boolean import Boolean, to_boolean
from poop.types.decimal_context import Context, a_context, localcontext_manager
from poop.types.decimal_signals import SIGNALS, mirror_of, native_answer
from poop.types.int import Int
from poop.types.named_tuple import named_tuple_class
from poop.types.object import Object
from poop.types.string import Str

# circular: _bridge imports decimal_
lazy from poop.types._bridge import to_poop, to_python
lazy from poop.types.none import none
lazy from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import NotImplementedType

    from poop.types.float import Float
    from poop.types.none import NoneClass

    type Operand = Decimal | Int | Boolean
    type Ctx = Context | NoneClass | None
    type Rounding = Str | NoneClass | None


def _operand(value: object) -> object:
    """The native operand a `decimal` method is handed.

    Crossed whole, so a `tuple` of digits arrives as one and anything `decimal`
    declines is refused in CPython's words, which name a kind and no construct:
    `conversion from float to Decimal is not supported`.
    """
    return to_python(value)


def _rounding(value: object, selector: str) -> str | None:
    if _is_absent(value):
        return None
    raw = to_python(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s rounding must be one of Decimal's ROUND_ constants"
    )


def _coerced(value: object) -> decimal.Decimal | int | None:
    """The native operand of an operator, or `None` where `decimal` declines one."""
    if isinstance(value, Decimal):
        return value._value
    if isinstance(value, Boolean):
        return int(bool(value))
    if isinstance(value, Int):
        return value._value
    return None


def _native(value: object, context: decimal.Context | None) -> decimal.Decimal:
    """What `Decimal(value)` builds from a POOP value."""
    if isinstance(value, Decimal):
        return value._value
    if isinstance(value, Str):
        try:
            return decimal.Decimal(value._value, context)
        except decimal.InvalidOperation as exc:
            reraise_programs_own(exc)
            raise mirror_of(decimal.InvalidOperation)(
                f"{value._value!r} is not a valid Decimal"
            ) from None
    raw = to_python(value)
    if isinstance(raw, int | float | tuple | list):
        return native_answer(decimal.Decimal, raw, context)
    raise mirrors.TypeError(
        f"conversion from {type(value).__name__} to Decimal is not supported"
    )


_DecimalTuple = named_tuple_class("DecimalTuple", ["sign", "digits", "exponent"], [])


class Decimal(_NumericCompareMixin, Object, name="Decimal"):
    """Python's `Decimal`: an exact decimal number, `Decimal("1.10")`.

    The class also carries the `decimal` module's names, so a program needs
    only this one: its constants are attributes, its functions and contexts
    are messages of the class.
    """

    __slots__ = ("_value",)

    def __init_subclass__(cls, *, name: str | None = None, **kwargs: object) -> None:
        super().__init_subclass__(name=name, **kwargs)
        value_first(cls, Decimal.__init__)

    def __init__(self, value: object = None, context: Ctx = None) -> None:
        if isinstance(value, decimal.Decimal):
            self._value = value
            return
        ctx = a_context(context, "Decimal")
        self._value = decimal.Decimal(0) if value is None else _native(value, ctx)

    # `decimal`'s names, on the class side.

    ROUND_UP = Str(decimal.ROUND_UP)
    ROUND_DOWN = Str(decimal.ROUND_DOWN)
    ROUND_CEILING = Str(decimal.ROUND_CEILING)
    ROUND_FLOOR = Str(decimal.ROUND_FLOOR)
    ROUND_HALF_UP = Str(decimal.ROUND_HALF_UP)
    ROUND_HALF_DOWN = Str(decimal.ROUND_HALF_DOWN)
    ROUND_HALF_EVEN = Str(decimal.ROUND_HALF_EVEN)
    ROUND_05UP = Str(decimal.ROUND_05UP)
    MAX_PREC = Int(decimal.MAX_PREC)
    MAX_EMAX = Int(decimal.MAX_EMAX)
    MIN_EMIN = Int(decimal.MIN_EMIN)
    MIN_ETINY = Int(decimal.MIN_ETINY)
    IEEE_CONTEXT_MAX_BITS = Int(decimal.IEEE_CONTEXT_MAX_BITS)
    SPEC_VERSION = Str(decimal.SPEC_VERSION)
    HAVE_THREADS = to_boolean(decimal.HAVE_THREADS)
    HAVE_CONTEXTVAR = to_boolean(decimal.HAVE_CONTEXTVAR)

    Context = Context
    DefaultContext = Context(decimal.DefaultContext)
    BasicContext = Context(decimal.BasicContext)
    ExtendedContext = Context(decimal.ExtendedContext)

    DecimalException = SIGNALS["DecimalException"]
    Clamped = SIGNALS["Clamped"]
    InvalidOperation = SIGNALS["InvalidOperation"]
    ConversionSyntax = SIGNALS["ConversionSyntax"]
    DivisionImpossible = SIGNALS["DivisionImpossible"]
    DivisionUndefined = SIGNALS["DivisionUndefined"]
    InvalidContext = SIGNALS["InvalidContext"]
    DivisionByZero = SIGNALS["DivisionByZero"]
    Inexact = SIGNALS["Inexact"]
    Rounded = SIGNALS["Rounded"]
    Subnormal = SIGNALS["Subnormal"]
    Overflow = SIGNALS["Overflow"]
    Underflow = SIGNALS["Underflow"]
    FloatOperation = SIGNALS["FloatOperation"]

    @staticmethod
    def getcontext() -> Context:
        return Context._of(decimal.getcontext())

    @staticmethod
    def setcontext(context: Context, /) -> NoneClass:
        native = a_context(context, "setcontext")
        if native is None:
            raise mirrors.TypeError(
                "#setcontext expects a Context, as in Decimal.Context(prec=6)"
            )
        decimal.setcontext(native)
        return none

    @staticmethod
    def localcontext(ctx: Ctx = None, **kwargs: object) -> object:
        """A context manager for `With`, answering a copy of `ctx` to its body."""
        return localcontext_manager(ctx, kwargs)

    @staticmethod
    def IEEEContext(bits: Int, /) -> Context:
        return Context(
            native_answer(decimal.IEEEContext, an_int(bits, "IEEEContext", "bits"))
        )

    # Conversions from a number.

    @classmethod
    def from_float(cls, f: Float | Int | Boolean, /) -> Decimal:
        return wrapped_instance(
            cls, native_answer(decimal.Decimal.from_float, _operand(f))
        )

    @classmethod
    def from_number(cls, number: Float | Int | Boolean | Decimal, /) -> Decimal:
        return wrapped_instance(
            cls, native_answer(decimal.Decimal.from_number, _operand(number))
        )

    # The value's own messages, under `decimal.Decimal`'s names. Each hands
    # its operands and context to the native method and answers its value.

    def _call(self, selector: str, *args: object, context: object) -> object:
        method: Callable[..., object] = getattr(self._value, selector)
        return native_answer(method, *args, context=a_context(context, selector))

    def _decimal(self, selector: str, *args: object, context: object) -> Decimal:
        return Decimal(
            cast("decimal.Decimal", self._call(selector, *args, context=context))
        )

    def _with(self, selector: str, other: object, context: object) -> Decimal:
        return self._decimal(selector, _operand(other), context=context)

    def adjusted(self) -> Int:
        return Int(self._value.adjusted())

    def as_integer_ratio(self) -> Tuple:
        n, d = native_answer(self._value.as_integer_ratio)
        return Tuple(Int(n), Int(d))

    def as_tuple(self) -> Tuple:
        """The `DecimalTuple` of sign, digits and exponent `Decimal.as_tuple` answers."""
        sign, digits, exponent = self._value.as_tuple()
        return _DecimalTuple(
            Int(sign), to_poop(digits), cast("Object", to_poop(exponent))
        )

    def canonical(self) -> Decimal:
        return self

    def compare(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("compare", other, context)

    def compare_signal(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("compare_signal", other, context)

    def compare_total(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("compare_total", other, context)

    def compare_total_mag(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("compare_total_mag", other, context)

    def conjugate(self) -> Decimal:
        return self

    def copy_abs(self) -> Decimal:
        return Decimal(self._value.copy_abs())

    def copy_negate(self) -> Decimal:
        return Decimal(self._value.copy_negate())

    def copy_sign(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("copy_sign", other, context)

    def exp(self, context: Ctx = None) -> Decimal:
        return self._decimal("exp", context=context)

    def fma(self, other: Operand, third: Operand, /, context: Ctx = None) -> Decimal:
        return self._decimal("fma", _operand(other), _operand(third), context=context)

    def is_canonical(self) -> Boolean:
        return to_boolean(self._value.is_canonical())

    def is_finite(self) -> Boolean:
        return to_boolean(self._value.is_finite())

    def is_infinite(self) -> Boolean:
        return to_boolean(self._value.is_infinite())

    def is_nan(self) -> Boolean:
        return to_boolean(self._value.is_nan())

    def is_normal(self, context: Ctx = None) -> Boolean:
        return to_boolean(bool(self._call("is_normal", context=context)))

    def is_qnan(self) -> Boolean:
        return to_boolean(self._value.is_qnan())

    def is_signed(self) -> Boolean:
        return to_boolean(self._value.is_signed())

    def is_snan(self) -> Boolean:
        return to_boolean(self._value.is_snan())

    def is_subnormal(self, context: Ctx = None) -> Boolean:
        return to_boolean(bool(self._call("is_subnormal", context=context)))

    def is_zero(self) -> Boolean:
        return to_boolean(self._value.is_zero())

    def ln(self, context: Ctx = None) -> Decimal:
        return self._decimal("ln", context=context)

    def log10(self, context: Ctx = None) -> Decimal:
        return self._decimal("log10", context=context)

    def logb(self, context: Ctx = None) -> Decimal:
        return self._decimal("logb", context=context)

    def logical_and(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("logical_and", other, context)

    def logical_invert(self, context: Ctx = None) -> Decimal:
        return self._decimal("logical_invert", context=context)

    def logical_or(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("logical_or", other, context)

    def logical_xor(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("logical_xor", other, context)

    def max(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("max", other, context)

    def max_mag(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("max_mag", other, context)

    def min(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("min", other, context)

    def min_mag(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("min_mag", other, context)

    def next_minus(self, context: Ctx = None) -> Decimal:
        return self._decimal("next_minus", context=context)

    def next_plus(self, context: Ctx = None) -> Decimal:
        return self._decimal("next_plus", context=context)

    def next_toward(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("next_toward", other, context)

    def normalize(self, context: Ctx = None) -> Decimal:
        return self._decimal("normalize", context=context)

    def number_class(self, context: Ctx = None) -> Str:
        return Str(str(self._call("number_class", context=context)))

    def quantize(
        self, exp: Operand, rounding: Rounding = None, context: Ctx = None
    ) -> Decimal:
        return self._decimal(
            "quantize",
            _operand(exp),
            _rounding(rounding, "quantize"),
            context=context,
        )

    def radix(self) -> Decimal:
        return Decimal(self._value.radix())

    @property
    def real(self) -> Decimal:
        return self

    @property
    def imag(self) -> Decimal:
        return Decimal(self._value.imag)

    def remainder_near(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("remainder_near", other, context)

    def rotate(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("rotate", other, context)

    def same_quantum(self, other: Operand, /, context: Ctx = None) -> Boolean:
        return to_boolean(
            bool(self._call("same_quantum", _operand(other), context=context))
        )

    def scaleb(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("scaleb", other, context)

    def shift(self, other: Operand, /, context: Ctx = None) -> Decimal:
        return self._with("shift", other, context)

    def sqrt(self, context: Ctx = None) -> Decimal:
        return self._decimal("sqrt", context=context)

    def to_eng_string(self, context: Ctx = None) -> Str:
        return Str(str(self._call("to_eng_string", context=context)))

    def to_integral(self, rounding: Rounding = None, context: Ctx = None) -> Decimal:
        return self._integral("to_integral", rounding, context)

    def to_integral_exact(
        self, rounding: Rounding = None, context: Ctx = None
    ) -> Decimal:
        return self._integral("to_integral_exact", rounding, context)

    def to_integral_value(
        self, rounding: Rounding = None, context: Ctx = None
    ) -> Decimal:
        return self._integral("to_integral_value", rounding, context)

    def _integral(self, selector: str, rounding: object, context: object) -> Decimal:
        return self._decimal(selector, _rounding(rounding, selector), context=context)

    # The builtins a `Decimal` has a slot for, as messages.

    def negated(self) -> Decimal:
        return self.__neg__()

    def positive(self) -> Decimal:
        # Rounded to the context, as Python's `+d` is.
        return Decimal(native_answer(operator.pos, self._value))

    def abs(self) -> Decimal:
        return self.__abs__()

    def round(self, ndigits: Int | NoneClass | None = None) -> Int | Decimal:
        if _is_absent(ndigits):
            return Int(native_answer(round, self._value))
        places = an_int(ndigits, "round", "ndigits")
        return Decimal(native_answer(round, self._value, places))

    __round__ = round

    def floor(self) -> Int:
        return Int(native_answer(self._value.__floor__))

    __floor__ = floor

    def ceil(self) -> Int:
        return Int(native_answer(self._value.__ceil__))

    __ceil__ = ceil

    def trunc(self) -> Int:
        return Int(native_answer(self._value.__trunc__))

    __trunc__ = trunc

    def pow(self, other: object, modulo: Int | NoneClass | None = None) -> object:
        if _is_absent(modulo):
            return answered(exchanged(self, other, "pow"), "Decimal", "pow", other)
        exponent = _coerced(other)
        if exponent is None:
            raise mirrors.TypeError(
                "pow's modulus is only defined when every operand is an int or "
                "a Decimal"
            )
        return Decimal(native_answer(pow, self._value, exponent, _coerced(modulo)))

    def divmod(self, other: object) -> Tuple:
        return answered(exchanged(self, other, "divmod"), "Decimal", "divmod", other)

    # The operators, against a `Decimal`, an `int` or a `bool`.

    def _arith(
        self,
        other: object,
        op: Callable[[decimal.Decimal | int, decimal.Decimal | int], decimal.Decimal],
        *,
        reflected: bool = False,
    ) -> Decimal | NotImplementedType:
        v = _coerced(other)
        if v is None:
            return NotImplemented
        if reflected:
            return Decimal(native_answer(op, v, self._value))
        return Decimal(native_answer(op, self._value, v))

    def __add__(self, other: object) -> Decimal | NotImplementedType:
        return self._arith(other, operator.add)

    def __radd__(self, other: object) -> Decimal | NotImplementedType:
        return self._arith(other, operator.add, reflected=True)

    def __sub__(self, other: object) -> Decimal | NotImplementedType:
        return self._arith(other, operator.sub)

    def __rsub__(self, other: object) -> Decimal | NotImplementedType:
        return self._arith(other, operator.sub, reflected=True)

    def __mul__(self, other: object) -> Decimal | NotImplementedType:
        return self._arith(other, operator.mul)

    def __rmul__(self, other: object) -> Decimal | NotImplementedType:
        return self._arith(other, operator.mul, reflected=True)

    def __truediv__(self, other: object) -> Decimal | NotImplementedType:
        return self._arith(other, operator.truediv)

    def __rtruediv__(self, other: object) -> Decimal | NotImplementedType:
        return self._arith(other, operator.truediv, reflected=True)

    def __floordiv__(self, other: object) -> Decimal | NotImplementedType:
        return self._arith(other, operator.floordiv)

    def __rfloordiv__(self, other: object) -> Decimal | NotImplementedType:
        return self._arith(other, operator.floordiv, reflected=True)

    def __mod__(self, other: object) -> Decimal | NotImplementedType:
        return self._arith(other, operator.mod)

    def __rmod__(self, other: object) -> Decimal | NotImplementedType:
        return self._arith(other, operator.mod, reflected=True)

    def __pow__(self, other: object) -> Decimal | NotImplementedType:
        return self._arith(other, operator.pow)

    def __rpow__(self, other: object, modulus: object = None) -> object:
        if not _is_absent(modulus):
            base = _coerced(other)
            if base is None:
                return NotImplemented
            return Decimal(native_answer(pow, base, self._value, _coerced(modulus)))
        return self._arith(other, operator.pow, reflected=True)

    def __divmod__(self, other: object) -> Tuple | NotImplementedType:
        v = _coerced(other)
        if v is None:
            return NotImplemented
        q, r = native_answer(divmod, self._value, v)
        return Tuple(Decimal(q), Decimal(r))

    def __rdivmod__(self, other: object) -> Tuple | NotImplementedType:
        v = _coerced(other)
        if v is None:
            return NotImplemented
        q, r = native_answer(divmod, v, self._value)
        return Tuple(Decimal(q), Decimal(r))

    def __neg__(self) -> Decimal:
        return Decimal(native_answer(operator.neg, self._value))

    def __abs__(self) -> Decimal:
        return Decimal(native_answer(abs, self._value))

    # Ordering and equality across the numeric tower live in
    # `_NumericCompareMixin`: CPython compares a `Decimal` with an `int`, a
    # `bool` and a `float` exactly, so the payload is handed over as it is.
    _rank: ClassVar[int] = 3

    def _order_value(self) -> int | float:
        return cast("float", self._value)

    def __hash__(self) -> int:
        return hash(self._value)

    def __bool__(self) -> bool:
        return bool(self._value)

    def __int__(self) -> int:
        return native_answer(int, self._value)

    def __float__(self) -> float:
        return float(self._value)

    def __complex__(self) -> complex:
        return complex(self._value)

    def __str__(self) -> str:
        return str(self._value)

    def __repr__(self) -> str:
        return repr(self._value)
