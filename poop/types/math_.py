"""`Math`, the injected class that mirrors Python's `math` module.

The one stdlib module a program reaches
(`doc/adr/0094-math-is-an-injected-class-mirroring-the-math-module.md`): its
constants are attributes, as `math.pi` is, and its functions are messages of
the class, under `math`'s names and with `math`'s parameters. Each guards its
arguments' kinds in POOP's words, hands the natives to `math`, and answers a
POOP value.
"""

import functools
import itertools
import math
import operator
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_collection, a_real_or_exact, an_int
from poop.types._bridge import to_poop
from poop.types._conversion import a_double
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._unequal import programs_own
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.decimal_ import Decimal
from poop.types.float import Float
from poop.types.fraction import Fraction
from poop.types.int import Int
from poop.types.object import Object
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.complex import Complex
    from poop.types.none import NoneClass

    type Real = Int | Float | Boolean
    type Number = Int | Float | Boolean | Complex


# What `sumprod` finds where the shorter of its collections has ended.
_ENDED: Any = object()


def _real(value: object, selector: str) -> Any:  # noqa: ANN401 — a native real
    # A `Decimal` or a `Fraction` too, as `math` takes any number with a
    # `__float__` (ADR 247), a program's among them (ADR 331).
    return a_double(value, selector)


def _own_slot(value: object, slot: str) -> Callable[[], Any] | None:
    """What a program's class writes for `floor`, `ceil` or `trunc`.

    It is answered as it is: Python's `floor` is an `int` by custom alone. A
    `MagicMock` answers as a program's own.
    """
    cls = type(value)
    if programs_own(cls, slot) or hasattr(cls, "_converts"):
        return cast("Callable[[], Any]", getattr(value, slot))
    return None


def _whole_or_real(value: object, selector: str) -> Any:  # noqa: ANN401 — a native real
    """`_real` for `floor` and `ceil`, which ask a value's `__floor__` or
    `__ceil__`, as every number has, and only then its `__float__`.
    """
    if isinstance(value, (Int, Float, Decimal, Fraction)):
        return a_real_or_exact(value, selector)
    return a_double(value, selector)


def _logged(value: object, selector: str) -> Any:  # noqa: ANN401 — a native real
    """`_real` for the logarithms, which read an `int` of any size as it is."""
    if isinstance(value, Int):
        return a_real_or_exact(value, selector)
    return a_double(value, selector)


def _reals(values: object, selector: str) -> list[Any]:
    return [_real(v, selector) for v in a_collection(values, selector)]


def _multiplies(value: object) -> bool:
    """Whether the program says how `value` is multiplied."""
    return any(programs_own(type(value), name) for name in ("__mul__", "__rmul__"))


def _times(left: Any, right: Any) -> Any:  # noqa: ANN401 — whatever the program's `*` answers
    return left * right


def _answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with a value refusal raised as its mirror.

    `math`'s sentences name no construct POOP forbids — `expected a
    nonnegative input, got -1.0`, `math range error` — so they pass through
    unchanged (ADR 38); only the class becomes the one `except_` catches.
    """
    try:
        return fn(*args, **kwargs)
    except ZeroDivisionError as exc:
        reraise_programs_own(exc)
        raise mirrors.ZeroDivisionError(str(exc)) from None
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


def _real_answer(fn: Callable[[float], float], x: Real, selector: str) -> Float:
    return Float(_answer(fn, _real(x, selector)))


def _non_negative(value: object, selector: str) -> int:
    # CPython: `isqrt() argument must be nonnegative`, `factorial() not
    # defined for negative values`, `n must be a non-negative integer` — the
    # function as a call, or a parameter name the program never wrote.
    n = an_int(value, selector, "n")
    if n < 0:
        raise mirrors.ValueError(f"#{selector} needs a non-negative argument, got {n}")
    return n


def _draws(value: object, selector: str) -> int:
    k = an_int(value, selector, "k")
    if k < 0:
        raise mirrors.ValueError(f"#{selector}'s k must be non-negative, got {k}")
    return k


@final
class Math(Object, name="Math"):
    """Python's `math`, as a class: `Math.pi`, `Math.sqrt(2)`.

    Every public name of Python 3.15's `math` but the `integer` namespace,
    whose six functions `math` answers under the same names.
    `tests/test_types/test_math.py` holds the class to `dir(math)`, so a
    function a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    pi = Float(math.pi)
    e = Float(math.e)
    tau = Float(math.tau)
    inf = Float(math.inf)
    nan = Float(math.nan)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Math has no instances — send its functions to the class, "
            "as in Math.sqrt(2)"
        )

    # Number-theoretic functions — `math.integer`'s six.

    @staticmethod
    def comb(n: Int, k: Int, /) -> Int:
        return Int(math.comb(_non_negative(n, "comb"), _draws(k, "comb")))

    @staticmethod
    def factorial(n: Int, /) -> Int:
        return Int(math.factorial(_non_negative(n, "factorial")))

    @staticmethod
    def gcd(*integers: Int) -> Int:
        return Int(math.gcd(*(an_int(i, "gcd", "operand") for i in integers)))

    @staticmethod
    def isqrt(n: Int, /) -> Int:
        return Int(math.isqrt(_non_negative(n, "isqrt")))

    @staticmethod
    def lcm(*integers: Int) -> Int:
        return Int(math.lcm(*(an_int(i, "lcm", "operand") for i in integers)))

    @staticmethod
    def perm(n: Int, k: Int | NoneClass | None = None, /) -> Int:
        count = _non_negative(n, "perm")
        if _is_absent(k):
            return Int(math.perm(count))
        return Int(math.perm(count, _draws(k, "perm")))

    # Floating-point arithmetic.

    @staticmethod
    def ceil(x: Real, /) -> Int:
        own = _own_slot(x, "__ceil__")
        if own is not None:
            return own()
        return Int(_answer(math.ceil, _whole_or_real(x, "ceil")))

    @staticmethod
    def fabs(x: Real, /) -> Float:
        return _real_answer(math.fabs, x, "fabs")

    @staticmethod
    def floor(x: Real, /) -> Int:
        own = _own_slot(x, "__floor__")
        if own is not None:
            return own()
        return Int(_answer(math.floor, _whole_or_real(x, "floor")))

    @staticmethod
    def fma(x: Real, y: Real, z: Real, /) -> Float:
        return Float(
            _answer(math.fma, _real(x, "fma"), _real(y, "fma"), _real(z, "fma"))
        )

    @staticmethod
    def fmax(x: Real, y: Real, /) -> Float:
        return Float(_answer(math.fmax, _real(x, "fmax"), _real(y, "fmax")))

    @staticmethod
    def fmin(x: Real, y: Real, /) -> Float:
        return Float(_answer(math.fmin, _real(x, "fmin"), _real(y, "fmin")))

    @staticmethod
    def fmod(x: Real, y: Real, /) -> Float:
        return Float(_answer(math.fmod, _real(x, "fmod"), _real(y, "fmod")))

    @staticmethod
    def modf(x: Real, /) -> Tuple:
        fraction, whole = _answer(math.modf, _real(x, "modf"))
        return Tuple(Float(fraction), Float(whole))

    @staticmethod
    def remainder(x: Real, y: Real, /) -> Float:
        return Float(
            _answer(math.remainder, _real(x, "remainder"), _real(y, "remainder"))
        )

    @staticmethod
    def trunc(x: Real, /) -> Int:
        own = _own_slot(x, "__trunc__")
        if own is not None:
            return own()
        return Int(_answer(math.trunc, a_real_or_exact(x, "trunc")))

    # Floating-point manipulation.

    @staticmethod
    def copysign(x: Real, y: Real, /) -> Float:
        return Float(_answer(math.copysign, _real(x, "copysign"), _real(y, "copysign")))

    @staticmethod
    def frexp(x: Real, /) -> Tuple:
        mantissa, exponent = _answer(math.frexp, _real(x, "frexp"))
        return Tuple(Float(mantissa), Int(exponent))

    @staticmethod
    def isclose(
        a: Real,
        b: Real,
        *,
        rel_tol: Real | MISSING = MISSING,
        abs_tol: Real | MISSING = MISSING,
    ) -> Boolean:
        tolerances = {
            name: _real(value, "isclose")
            for name, value in (("rel_tol", rel_tol), ("abs_tol", abs_tol))
            if value is not MISSING
        }
        return to_boolean(
            _answer(
                math.isclose, _real(a, "isclose"), _real(b, "isclose"), **tolerances
            )
        )

    @staticmethod
    def isfinite(x: Real, /) -> Boolean:
        return to_boolean(math.isfinite(_real(x, "isfinite")))

    @staticmethod
    def isinf(x: Real, /) -> Boolean:
        return to_boolean(math.isinf(_real(x, "isinf")))

    @staticmethod
    def isnan(x: Real, /) -> Boolean:
        return to_boolean(math.isnan(_real(x, "isnan")))

    @staticmethod
    def isnormal(x: Real, /) -> Boolean:
        return to_boolean(math.isnormal(_real(x, "isnormal")))

    @staticmethod
    def issubnormal(x: Real, /) -> Boolean:
        return to_boolean(math.issubnormal(_real(x, "issubnormal")))

    @staticmethod
    def ldexp(x: Real, i: Int, /) -> Float:
        return Float(_answer(math.ldexp, _real(x, "ldexp"), an_int(i, "ldexp", "i")))

    @staticmethod
    def nextafter(
        x: Real, y: Real, /, *, steps: Int | NoneClass | None = None
    ) -> Float:
        count = None if _is_absent(steps) else an_int(steps, "nextafter", "steps")
        return Float(
            _answer(
                math.nextafter,
                _real(x, "nextafter"),
                _real(y, "nextafter"),
                steps=count,
            )
        )

    @staticmethod
    def signbit(x: Real, /) -> Boolean:
        return to_boolean(math.signbit(_real(x, "signbit")))

    @staticmethod
    def ulp(x: Real, /) -> Float:
        return _real_answer(math.ulp, x, "ulp")

    # Power, exponential and logarithmic functions.

    @staticmethod
    def cbrt(x: Real, /) -> Float:
        return _real_answer(math.cbrt, x, "cbrt")

    @staticmethod
    def exp(x: Real, /) -> Float:
        return _real_answer(math.exp, x, "exp")

    @staticmethod
    def exp2(x: Real, /) -> Float:
        return _real_answer(math.exp2, x, "exp2")

    @staticmethod
    def expm1(x: Real, /) -> Float:
        return _real_answer(math.expm1, x, "expm1")

    @staticmethod
    def log(x: Real, base: Real | MISSING = MISSING, /) -> Float:
        if base is MISSING:
            return Float(_answer(math.log, _logged(x, "log")))
        return Float(_answer(math.log, _logged(x, "log"), _logged(base, "log")))

    @staticmethod
    def log1p(x: Real, /) -> Float:
        return _real_answer(math.log1p, x, "log1p")

    @staticmethod
    def log2(x: Real, /) -> Float:
        return Float(_answer(math.log2, _logged(x, "log2")))

    @staticmethod
    def log10(x: Real, /) -> Float:
        return Float(_answer(math.log10, _logged(x, "log10")))

    @staticmethod
    def pow(x: Real, y: Real, /) -> Float:
        return Float(_answer(math.pow, _real(x, "pow"), _real(y, "pow")))

    @staticmethod
    def sqrt(x: Real, /) -> Float:
        return _real_answer(math.sqrt, x, "sqrt")

    # Summation and product functions.

    @staticmethod
    def dist(p: object, q: object, /) -> Float:
        return Float(_answer(math.dist, _reals(p, "dist"), _reals(q, "dist")))

    @staticmethod
    def fsum(seq: object, /) -> Float:
        return Float(_answer(math.fsum, _reals(seq, "fsum")))

    @staticmethod
    def hypot(*coordinates: Real) -> Float:
        return Float(_answer(math.hypot, *(_real(c, "hypot") for c in coordinates)))

    @staticmethod
    def prod(iterable: object, /, *, start: Number | MISSING = MISSING) -> Object:
        given = list(a_collection(iterable, "prod"))
        if any(map(_multiplies, (start, *given))):
            first_given = Int(1) if start is MISSING else start
            return functools.reduce(_times, given, first_given)
        factors = [a_real_or_exact(f, "prod", real=False) for f in given]
        first = 1 if start is MISSING else a_real_or_exact(start, "prod", real=False)
        return to_poop(_answer(math.prod, factors, start=first))

    @staticmethod
    def sumprod(p: object, q: object, /) -> Object:
        lefts: list[Object] = []
        rights: list[Object] = []
        # Together, as Python walks them: the longer one may have no end.
        for left, right in itertools.zip_longest(
            a_collection(p, "sumprod"), a_collection(q, "sumprod"), fillvalue=_ENDED
        ):
            if left is _ENDED or right is _ENDED:
                raise mirrors.ValueError("Inputs are not the same length")
            lefts.append(left)
            rights.append(right)
        if any(map(_multiplies, (*lefts, *rights))):
            products = map(_times, lefts, rights, strict=True)
            return functools.reduce(operator.add, products, cast("Any", Int(0)))
        return to_poop(
            _answer(
                math.sumprod,
                [a_real_or_exact(v, "sumprod") for v in lefts],
                [a_real_or_exact(v, "sumprod") for v in rights],
            )
        )

    # Angular conversion.

    @staticmethod
    def degrees(x: Real, /) -> Float:
        return _real_answer(math.degrees, x, "degrees")

    @staticmethod
    def radians(x: Real, /) -> Float:
        return _real_answer(math.radians, x, "radians")

    # Trigonometric functions.

    @staticmethod
    def acos(x: Real, /) -> Float:
        return _real_answer(math.acos, x, "acos")

    @staticmethod
    def asin(x: Real, /) -> Float:
        return _real_answer(math.asin, x, "asin")

    @staticmethod
    def atan(x: Real, /) -> Float:
        return _real_answer(math.atan, x, "atan")

    @staticmethod
    def atan2(y: Real, x: Real, /) -> Float:
        return Float(_answer(math.atan2, _real(y, "atan2"), _real(x, "atan2")))

    @staticmethod
    def cos(x: Real, /) -> Float:
        return _real_answer(math.cos, x, "cos")

    @staticmethod
    def sin(x: Real, /) -> Float:
        return _real_answer(math.sin, x, "sin")

    @staticmethod
    def tan(x: Real, /) -> Float:
        return _real_answer(math.tan, x, "tan")

    # Hyperbolic functions.

    @staticmethod
    def acosh(x: Real, /) -> Float:
        return _real_answer(math.acosh, x, "acosh")

    @staticmethod
    def asinh(x: Real, /) -> Float:
        return _real_answer(math.asinh, x, "asinh")

    @staticmethod
    def atanh(x: Real, /) -> Float:
        return _real_answer(math.atanh, x, "atanh")

    @staticmethod
    def cosh(x: Real, /) -> Float:
        return _real_answer(math.cosh, x, "cosh")

    @staticmethod
    def sinh(x: Real, /) -> Float:
        return _real_answer(math.sinh, x, "sinh")

    @staticmethod
    def tanh(x: Real, /) -> Float:
        return _real_answer(math.tanh, x, "tanh")

    # Special functions.

    @staticmethod
    def erf(x: Real, /) -> Float:
        return _real_answer(math.erf, x, "erf")

    @staticmethod
    def erfc(x: Real, /) -> Float:
        return _real_answer(math.erfc, x, "erfc")

    @staticmethod
    def gamma(x: Real, /) -> Float:
        return _real_answer(math.gamma, x, "gamma")

    @staticmethod
    def lgamma(x: Real, /) -> Float:
        return _real_answer(math.lgamma, x, "lgamma")
