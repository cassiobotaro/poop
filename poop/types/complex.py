import decimal
import operator
from typing import TYPE_CHECKING, Any

from poop.types._alias import wrapped_instance
from poop.types._conversion import a_c_complex
from poop.types._message import answered
from poop.types._numeric_compare import _num_value
from poop.types._sentinel import NOT_NUMERIC
from poop.types._unequal import unequal
from poop.types.boolean import Boolean, to_boolean
from poop.types.object import Object

# circular: float imports complex
lazy from poop.types.float import Float

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import NotImplementedType

    from poop.types.int import Int


class Complex(Object, name="complex"):
    __slots__ = ("_value",)

    def __init__(self, value: complex | Complex) -> None:
        self._value = value._value if isinstance(value, Complex) else value

    @property
    def real(self) -> Float:
        return Float(self._value.real)

    @property
    def imag(self) -> Float:
        return Float(self._value.imag)

    @classmethod
    def from_number(cls, x: Int | Float | Complex | Boolean) -> Complex:
        """Python 3.14's `complex.from_number`: a number, and only a number.

        `complex(x)` also reads text; this is the constructor that refuses it.
        The `Float` twin takes the real rungs; this one takes a complex too.
        """
        return wrapped_instance(cls, complex(a_c_complex(x, "from_number")))

    def conjugate(self) -> Complex:
        return Complex(self._value.conjugate())

    def __abs__(self) -> Float:
        return Float(abs(self._value))

    def abs(self) -> Float:
        return self.__abs__()

    @staticmethod
    def _addend(other: object) -> complex | None:
        """The native `other` is computed with, or `None` where Python takes none.

        As it is, not made a `complex`: Python adds and multiplies a real
        operand to each part alone, so `complex("inf") * 3` has no `nan` for
        an imaginary part (ADR 313). A `Decimal` it refuses.
        """
        if isinstance(other, Complex):
            return other._value
        value: Any = _num_value(other)
        refused = value is NOT_NUMERIC or isinstance(value, decimal.Decimal)
        return None if refused else value

    def _coerce(self, other: object) -> complex | None:
        if isinstance(other, Complex):
            return other._value
        # The rest of the tower's coercion: an `Int`, a `Float`, or a Boolean
        # folded in as 1/0 — `True + (1+2j)`, `(1+2j) ** True` all coerce.
        value = _num_value(other)
        return None if value is NOT_NUMERIC else complex(value)

    def _arith(
        self,
        other: object,
        op: Callable[[complex, complex], complex],
        *,
        reflected: bool = False,
    ) -> Complex | NotImplementedType:
        """`self op other`, or `other op self` when `reflected`.

        For any operand `_addend` takes; anything else answers
        `NotImplemented`.
        """
        v = self._addend(other)
        if v is None:
            return NotImplemented
        return Complex(op(v, self._value) if reflected else op(self._value, v))

    def __add__(self, other: object) -> Complex | NotImplementedType:
        return self._arith(other, operator.add)

    __radd__ = __add__  # `+` commutes

    def __sub__(self, other: object) -> Complex | NotImplementedType:
        return self._arith(other, operator.sub)

    def __rsub__(self, other: object) -> Complex | NotImplementedType:
        return self._arith(other, operator.sub, reflected=True)

    def __mul__(self, other: object) -> Complex | NotImplementedType:
        return self._arith(other, operator.mul)

    __rmul__ = __mul__  # `*` commutes

    def __truediv__(self, other: object) -> Complex | NotImplementedType:
        return self._arith(other, operator.truediv)

    def __rtruediv__(self, other: object) -> Complex | NotImplementedType:
        return self._arith(other, operator.truediv, reflected=True)

    def __pow__(self, other: object) -> Complex | NotImplementedType:
        return self._arith(other, operator.pow)

    def __rpow__(self, other: object) -> Complex | NotImplementedType:
        return self._arith(other, operator.pow, reflected=True)

    def pow(self, other: object) -> Complex:
        # `no_pow` names `a.pow(b)` as the substitute for the builtin, so
        # `Complex` answers it as it answers `abs()` and `negated()`:
        # `complex(1, 1).pow(2)` computes what `complex(1, 1) ** 2` does.
        return answered(self.__pow__(other), "complex", "pow", other)

    def negated(self) -> Complex:
        return Complex(-self._value)

    def positive(self) -> Complex:
        return Complex(+self._value)

    def __neg__(self) -> Complex:
        return self.negated()

    # Equality bridges to the rest of the numeric tower, mirroring CPython,
    # where ``complex(1, 0) == 1`` and ``complex(1, 0) == True`` are True.
    def __eq__(self, other: object) -> Boolean:
        v = self._coerce(other)
        return unequal(other) if v is None else to_boolean(self._value == v)

    def __hash__(self) -> int:
        return hash(self._value)

    def __complex__(self) -> complex:
        return self._value

    def __bool__(self) -> bool:
        # `bool(0j)` is False in CPython; without this, Complex would
        # inherit Object's default (always-truthy) and answer True for
        # zero, corrupting `not_()`, `assert_()`, and conditionals.
        return self._value != 0

    def __str__(self) -> str:
        return repr(self._value)
