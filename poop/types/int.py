import builtins
import operator
from typing import TYPE_CHECKING, cast

from poop.types import mirrors
from poop.types._alias import wrapped_instance
from poop.types._argument import Key, an_int, byte_order, byte_source
from poop.types._message import answered, article
from poop.types._minmax import _minmax
from poop.types._numeric_compare import (
    _num_value,
    _NumericCompareMixin,
)
from poop.types._raised import reraise_programs_own
from poop.types._reflected import answers_itself, exchanged
from poop.types._sentinel import MISSING, NOT_INTEGRAL, NOT_NUMERIC
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types.boolean import Boolean, true
from poop.types.object import Object

# circular: float imports int, and _bridge imports both
lazy from poop.types._bridge import to_poop

# circular: bytes imports int
lazy from poop.types.bytes import Bytes
lazy from poop.types.float import Float

# circular: string imports int
lazy from poop.types.string import Str

# circular: tuple imports int
lazy from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.complex import Complex
    from poop.types.none import NoneClass


def _integral_value(other: object) -> int | NOT_INTEGRAL:
    """Raw int behind an Int/Boolean operand, else the ``NOT_INTEGRAL`` sentinel.

    Bitwise and shift operators accept only integral operands: ``Int`` and
    ``Boolean`` (``bool`` is an ``int`` subclass, so ``5 & True == 1``). A
    ``Float`` or a foreign operand yields the sentinel, so the caller returns
    ``NotImplemented`` and CPython raises its faithful ``TypeError`` instead of
    leaking an ``AttributeError`` from a missing ``other._value``.
    """
    # `_num_value` already folds the tower — a `Boolean` to 1/0, an `Int` to
    # its payload — so the question left is whether what came back is an int.
    value = _num_value(other)
    return value if isinstance(value, int) else NOT_INTEGRAL


class Int(_NumericCompareMixin, Object, name="int"):
    __slots__ = ("_value",)

    def __init__(self, value: int | Int) -> None:
        self._value = value._value if isinstance(value, Int) else value

    def negated(self) -> Int:
        return Int(-self._value)

    def positive(self) -> Int:
        # `+x`, sent as a message (ADR 263).
        return Int(+self._value)

    def bit_invert(self) -> Int:
        return Int(~self._value)

    # Compare the operands themselves rather than reading `other._value`:
    # the numeric mixin folds a Boolean to 1/0 (`(1).min(True)` works, as
    # `bool` is an `int` subclass in CPython) and answers NotImplemented for a
    # foreign operand, so CPython raises the faithful comparison TypeError
    # instead of leaking #_value through does_not_understand. Wrapping in a
    # tuple keeps the no-`others` case answering self, unlike `max(x)`.
    # `Int | Boolean`, as `Boolean.max` says: the answer is one of the
    # operands, and `(0).max(True)` answers `True`. A cast to `Int`, mirroring
    # typeshed's `max(0, True)`, would deny that.
    # `key` is keyword-only, as CPython spells it: a positional block would be
    # indistinguishable from one more operand and compared as a value, so a
    # *comparable* extra argument would answer a plausible wrong number in
    # silence. `default` stays out; CPython refuses it alongside multiple
    # positional arguments too.
    def max(
        self,
        *others: Int | Float | Boolean,
        key: Key[Int | Float | Boolean] = None,
    ) -> Int | Float | Boolean:
        return _minmax(builtins.max, "#max", (self, *others), key, MISSING)

    def min(
        self,
        *others: Int | Float | Boolean,
        key: Key[Int | Float | Boolean] = None,
    ) -> Int | Float | Boolean:
        return _minmax(builtins.min, "#min", (self, *others), key, MISSING)

    def bit_count(self) -> Int:
        return Int(self._value.bit_count())

    def bit_length(self) -> Int:
        return Int(self._value.bit_length())

    def is_integer(self) -> Boolean:
        return true

    @property
    def real(self) -> Int:
        return self._plain()

    @property
    def imag(self) -> Int:
        return Int(0)

    @property
    def numerator(self) -> Int:
        return self._plain()

    @property
    def denominator(self) -> Int:
        return Int(1)

    def conjugate(self) -> Int:
        return self._plain()

    def _plain(self) -> Int:
        """This value as an `int` and nothing more, as Python answers one."""
        return self if type(self) is Int else Int(self._value)

    def as_integer_ratio(self) -> Tuple:
        return Tuple(self._plain(), Int(1))

    def to_bytes(
        self,
        length: Int | NoneClass | None = None,
        byteorder: Str | NoneClass | None = None,
        *,
        signed: Boolean | NoneClass | None = None,
    ) -> Bytes:
        return Bytes(
            self._value.to_bytes(
                an_int(length, "to_bytes", "length", 1),
                byte_order(byteorder, "to_bytes"),
                signed=_unwrap_bool(signed, False),
            )
        )

    @classmethod
    def from_bytes(
        cls,
        bytes: Bytes,  # noqa: A002 — the name Python gives it
        byteorder: Str | NoneClass | None = None,
        *,
        signed: Boolean | NoneClass | None = None,
    ) -> Int:
        return wrapped_instance(
            cls,
            int.from_bytes(
                byte_source(bytes, "from_bytes"),
                byte_order(byteorder, "from_bytes"),
                signed=_unwrap_bool(signed, False),
            ),
        )

    def abs(self) -> Int:
        return Int(abs(self._value))

    __abs__ = abs

    def _arith(
        self, other: object, op: Callable[[int, int | float], int | float]
    ) -> Int | Float:
        """`self op other`, an `Int` beside an `Int` and a `Float` beside a `Float`.

        Written once and handed the operator, as `_OrderedMixin._compare` is.
        Anything outside the pair answers `NotImplemented`, so the operand's
        reflected method runs — `Str`/`Bytes` repeat for `*`, `Boolean` and
        `Complex` for the rest.
        """
        if not isinstance(other, (Int, Float)):
            return NotImplemented
        if isinstance(other, Float) and answers_itself(other, op):
            return NotImplemented
        # An `int` answer is an `Int`, a `float` one a `Float`, whichever
        # operator produced it. Branched here rather than through `to_poop`:
        # ty reads `int | float` as `float` and would answer `Float` alone.
        raw = op(self._value, other._value)
        return Int(raw) if isinstance(raw, int) else Float(raw)

    def __add__(self, other: object) -> Int | Float:
        return self._arith(other, operator.add)

    def __sub__(self, other: object) -> Int | Float:
        return self._arith(other, operator.sub)

    def __mul__(self, other: object) -> Int | Float:
        return self._arith(other, operator.mul)

    def __truediv__(self, other: object) -> Float:
        # `/` answers a `float` on every pair, so `_arith` answers a `Float`.
        return cast("Float", self._arith(other, operator.truediv))

    def __floordiv__(self, other: object) -> Int | Float:
        return self._arith(other, operator.floordiv)

    def __mod__(self, other: object) -> Int | Float:
        return self._arith(other, operator.mod)

    def __pow__(
        self, other: object, modulus: Int | Boolean | NoneClass | None = None
    ) -> Int | Float | Complex:
        if not isinstance(other, (Int, Float)):
            return NotImplemented  # let other.__rpow__ run (Boolean, Complex)
        if isinstance(other, Float) and answers_itself(other, operator.pow):
            return NotImplemented
        if _is_absent(modulus):
            return to_poop(self._value**other._value)
        if not isinstance(other, Int):
            raise mirrors.TypeError(
                "pow's modulus is only defined when both operands are ints"
            )
        # Guarded here because CPython's three-operand form names all three —
        # `unsupported operand type(s) for ** or pow(): 'int', 'int', 'str'` —
        # a shape no rewording of the binary message would reach.
        # Both rungs of the index tower, as every index-taking message admits:
        # CPython's `pow(2, 3, True)` is `0`.
        if not isinstance(modulus, (Int, Boolean)):
            raise mirrors.TypeError(
                f"pow's modulus must be an int, got {article(type(modulus).__name__)}"
            )
        raw_modulus = operator.index(modulus)
        # The third way a modulus can be wrong, and the one left to CPython:
        # `pow() 3rd argument cannot be 0` names the builtin `no_pow` forbids,
        # spelt as the call this message substitutes.
        if raw_modulus == 0:
            raise mirrors.ValueError("pow's modulus cannot be 0")
        return Int(pow(self._value, other._value, raw_modulus))

    def pow(
        self, other: object, modulus: Int | Boolean | NoneClass | None = None
    ) -> object:
        # The reflected half is part of the operation, not an extra: `__pow__`
        # answers `NotImplemented` for a `Complex` *on purpose*, so `pow` falls
        # through to `Complex.__rpow__` as the `**` operator does, and computes
        # what the operator and the builtin it replaces compute. A modulus goes
        # along, as Python 3.14 sends it
        # (`doc/adr/0039-substitutes-mirror-the-full-builtin-signature-accessors-are-methods.md`).
        rest = () if _is_absent(modulus) else (modulus,)
        return answered(exchanged(self, other, "pow", *rest), "int", "pow", other)

    def __divmod__(self, other: object) -> Tuple:
        v = _num_value(other)
        # A `Decimal` or `Fraction` answers its own kind, as CPython's
        # `divmod(7, Decimal("2.5"))` does, so its `__rdivmod__` runs.
        if v is NOT_NUMERIC or not isinstance(v, (int, float)):
            return NotImplemented  # let other.__rdivmod__ run / faithful TypeError
        if isinstance(v, float) and answers_itself(other, divmod):
            return NotImplemented
        # A `float` operand answers floats, as CPython's `divmod(7, 2.0)` does;
        # the `int` operand — an `Int`, or a `Boolean` folded to 1/0 — ints.
        if isinstance(v, float):
            return Tuple(*map(Float, divmod(self._value, v)))
        return Tuple(*map(Int, divmod(self._value, v)))

    def divmod(self, other: object) -> Tuple:
        # The reflected half is part of the operation, as for `pow`
        # (`doc/adr/0280-an-int-s-divmod-answers-the-operand-s-kind.md`).
        return answered(exchanged(self, other, "divmod"), "int", "divmod", other)

    def _bitwise(
        self, other: object, op: Callable[[int, int], int], *, reflected: bool = False
    ) -> Int:
        """`self op other` for a shift or bitwise operator; `other op self`
        when `reflected`. An operand that is not integral answers
        `NotImplemented`.
        """
        v = _integral_value(other)
        if v is NOT_INTEGRAL:
            return NotImplemented
        return Int(op(v, self._value) if reflected else op(self._value, v))

    def __lshift__(self, other: object) -> Int:
        return self._bitwise(other, operator.lshift)

    def __rshift__(self, other: object) -> Int:
        return self._bitwise(other, operator.rshift)

    def __and__(self, other: object) -> Int:
        return self._bitwise(other, operator.and_)

    def __or__(self, other: object) -> Int:
        return self._bitwise(other, operator.or_)

    def __xor__(self, other: object) -> Int:
        return self._bitwise(other, operator.xor)

    # Reflected bitwise/shift operators — CPython's int defines these too, so a
    # `<integral> OP Int` expression (e.g. `True << 5`, where Boolean has no
    # `__lshift__`) resolves here instead of leaking a TypeError.
    def __rlshift__(self, other: object) -> Int:
        return self._bitwise(other, operator.lshift, reflected=True)

    def __rrshift__(self, other: object) -> Int:
        return self._bitwise(other, operator.rshift, reflected=True)

    # `&`, `|` and `^` commute, so their reflected halves are the operators.
    __rand__ = __and__
    __ror__ = __or__
    __rxor__ = __xor__

    def ceil(self) -> Int:
        return self

    __ceil__ = ceil

    def floor(self) -> Int:
        return self

    __floor__ = floor

    def trunc(self) -> Int:
        return self

    __trunc__ = trunc

    def round(self, ndigits: Int | NoneClass | None = None) -> Int:
        n = an_int(ndigits, "round", "ndigits", None)
        return Int(round(self._value, n))

    __round__ = round

    # Ordering (__lt__/__le__/__gt__/__ge__) and equality (__eq__) across
    # the numeric tower live in _NumericCompareMixin, driven by _order_value()
    # below. __ne__ is Object's, flipping whatever __eq__ answers.
    def _order_value(self) -> int:
        return self._value

    def __hash__(self) -> int:
        return hash(self._value)

    def bin(self) -> Str:
        return Str(bin(self._value))

    def hex(self) -> Str:
        return Str(hex(self._value))

    def oct(self) -> Str:
        return Str(oct(self._value))

    def chr(self) -> Str:
        try:
            return Str(chr(self._value))
        except ValueError as exc:
            # CPython answers `chr() arg not in range(0x110000)` — the builtin
            # `no_chr` forbids, spelled as a call, with the bound in hex.
            reraise_programs_own(exc)
            raise mirrors.ValueError(
                f"{self._value} is not a character code — codes run from 0 to 1114111"
            ) from None

    def __int__(self) -> int:
        return self._value

    def __float__(self) -> float:
        return float(self._value)

    def __index__(self) -> int:
        # Python's index protocol, so an `Int` *is* an index: `xs.at(i)` hands
        # the wrapper straight to CPython. Unwrapping `i._value` by hand would
        # leak `#_value` for a foreign index and refuse a Boolean one.
        # Answering a native is required — CPython demands an `int` here, like
        # `__len__` and `__bool__`.
        return self._value

    def __bool__(self) -> bool:
        return self._value != 0

    def __str__(self) -> str:
        return str(self._value)
