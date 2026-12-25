"""`Cmath`, the injected class that mirrors Python's `cmath` module.

Built as `Math` is
(`doc/adr/0148-cmath-is-an-injected-class-mirroring-the-cmath-module.md`): its
constants are attributes, as `cmath.pi` is, and its functions are messages of
the class, under `cmath`'s names and with `cmath`'s parameters. Each takes any
number, a `complex` among them, and answers what `cmath` answers as a POOP
value.
"""

import cmath
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._conversion import a_c_complex, a_double
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types.boolean import to_boolean
from poop.types.complex import Complex
from poop.types.float import Float
from poop.types.object import Object
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.int import Int

    type Number = Int | Float | Boolean | Complex
    type Real = Int | Float | Boolean


def _number(value: object, selector: str) -> Any:  # noqa: ANN401 — a native number
    # A `Decimal` or a `Fraction` too, as `cmath` takes any number with a
    # `__float__` (ADR 314), a program's among them (ADR 331).
    return a_c_complex(value, selector)


def _answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with a value refusal raised as its mirror.

    `cmath`'s sentences name no construct POOP forbids — `math domain error`,
    `math range error` — so they pass through unchanged (ADR 38); only the
    class becomes the one `except_` catches.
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


def _complex(fn: Callable[[complex], complex], z: object, selector: str) -> Complex:
    return Complex(_answer(fn, _number(z, selector)))


@final
class Cmath(Object, name="Cmath"):
    """Python's `cmath`, as a class: `Cmath.sqrt(-1)`, `Cmath.phase(1j)`.

    Every public name of Python 3.15's `cmath`. `tests/test_types/test_cmath.py`
    holds the class to `dir(cmath)`, so a function a later Python adds fails
    the suite instead of going unmirrored.
    """

    __slots__ = ()

    pi = Float(cmath.pi)
    e = Float(cmath.e)
    tau = Float(cmath.tau)
    inf = Float(cmath.inf)
    nan = Float(cmath.nan)
    infj = Complex(cmath.infj)
    nanj = Complex(cmath.nanj)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Cmath has no instances — send its functions to the class, "
            "as in Cmath.sqrt(-1)"
        )

    # Conversions to and from polar coordinates.

    @staticmethod
    def phase(z: Number, /) -> Float:
        return Float(_answer(cmath.phase, _number(z, "phase")))

    @staticmethod
    def polar(z: Number, /) -> Tuple:
        modulus, angle = _answer(cmath.polar, _number(z, "polar"))
        return Tuple(Float(modulus), Float(angle))

    @staticmethod
    def rect(r: Real, phi: Real, /) -> Complex:
        return Complex(
            _answer(
                cmath.rect,
                a_double(r, "rect"),
                a_double(phi, "rect"),
            )
        )

    # Power and logarithmic functions.

    @staticmethod
    def exp(z: Number, /) -> Complex:
        return _complex(cmath.exp, z, "exp")

    @staticmethod
    def log(z: Number, base: Number | MISSING = MISSING, /) -> Complex:
        if base is MISSING:
            return _complex(cmath.log, z, "log")
        return Complex(_answer(cmath.log, _number(z, "log"), _number(base, "log")))

    @staticmethod
    def log10(z: Number, /) -> Complex:
        return _complex(cmath.log10, z, "log10")

    @staticmethod
    def sqrt(z: Number, /) -> Complex:
        return _complex(cmath.sqrt, z, "sqrt")

    # Trigonometric functions.

    @staticmethod
    def acos(z: Number, /) -> Complex:
        return _complex(cmath.acos, z, "acos")

    @staticmethod
    def asin(z: Number, /) -> Complex:
        return _complex(cmath.asin, z, "asin")

    @staticmethod
    def atan(z: Number, /) -> Complex:
        return _complex(cmath.atan, z, "atan")

    @staticmethod
    def cos(z: Number, /) -> Complex:
        return _complex(cmath.cos, z, "cos")

    @staticmethod
    def sin(z: Number, /) -> Complex:
        return _complex(cmath.sin, z, "sin")

    @staticmethod
    def tan(z: Number, /) -> Complex:
        return _complex(cmath.tan, z, "tan")

    # Hyperbolic functions.

    @staticmethod
    def acosh(z: Number, /) -> Complex:
        return _complex(cmath.acosh, z, "acosh")

    @staticmethod
    def asinh(z: Number, /) -> Complex:
        return _complex(cmath.asinh, z, "asinh")

    @staticmethod
    def atanh(z: Number, /) -> Complex:
        return _complex(cmath.atanh, z, "atanh")

    @staticmethod
    def cosh(z: Number, /) -> Complex:
        return _complex(cmath.cosh, z, "cosh")

    @staticmethod
    def sinh(z: Number, /) -> Complex:
        return _complex(cmath.sinh, z, "sinh")

    @staticmethod
    def tanh(z: Number, /) -> Complex:
        return _complex(cmath.tanh, z, "tanh")

    # Classification functions.

    @staticmethod
    def isfinite(z: Number, /) -> Boolean:
        return to_boolean(cmath.isfinite(_number(z, "isfinite")))

    @staticmethod
    def isinf(z: Number, /) -> Boolean:
        return to_boolean(cmath.isinf(_number(z, "isinf")))

    @staticmethod
    def isnan(z: Number, /) -> Boolean:
        return to_boolean(cmath.isnan(_number(z, "isnan")))

    @staticmethod
    def isclose(
        a: Number,
        b: Number,
        /,
        *,
        rel_tol: Real | MISSING = MISSING,
        abs_tol: Real | MISSING = MISSING,
    ) -> Boolean:
        tolerances = {
            name: a_double(value, "isclose")
            for name, value in (("rel_tol", rel_tol), ("abs_tol", abs_tol))
            if value is not MISSING
        }
        return to_boolean(
            _answer(
                cmath.isclose,
                _number(a, "isclose"),
                _number(b, "isclose"),
                **tolerances,
            )
        )
