import ast

from poop.transformers._arity import by_slot
from poop.transformers.base import BaseTransformer, BuiltinRewriter, call_at
from poop.types import mirrors
from poop.types._alias import builtin_alias
from poop.types._conversion import slot_value
from poop.types._message import article
from poop.types._sentinel import MISSING
from poop.types.boolean import Boolean
from poop.types.complex import Complex
from poop.types.decimal_ import Decimal
from poop.types.float import Float
from poop.types.fraction import Fraction
from poop.types.int import Int
from poop.types.string import Str


def _whole(value: object) -> Complex:
    """`complex(value)`, the one-argument form."""
    match value:
        case Str():
            # A text is parsed before its class is asked for anything.
            # `complex() arg is a malformed string` names the builtin as a
            # call; reworded as `int` and `float` are (`'zz' is not a valid
            # int`).
            try:
                return Complex(complex(value._value))
            except ValueError:
                raise mirrors.ValueError(
                    f"{value._value!r} is not a valid complex"
                ) from None
        case Complex() if type(value) is Complex:
            return value
    own = slot_value(value, "__complex__")
    if own is MISSING and not isinstance(value, (Complex, Float, Decimal)):
        own = slot_value(value, "__float__", "__index__")
    if own is not MISSING:
        return Complex(complex(own))
    match value:
        case Complex() | Decimal():
            return Complex(complex(value))
        case Int() | Float() | Fraction():
            return Complex(complex(value._value))
        case _:
            raise mirrors.TypeError(
                f"cannot convert {type(value).__qualname__} to complex"
            )


def _part(part: object, name: str, *slots: str) -> complex:
    """The native number `complex(real, imag)` reads from one of its parts."""
    if isinstance(part, Boolean):
        return int(bool(part))
    if not isinstance(part, Complex) or name == "real":
        own = slot_value(part, *slots)
        if own is not MISSING:
            return own
    if isinstance(part, (Int, Float, Decimal, Fraction)):
        return float(part._value)
    raise mirrors.TypeError(
        f"complex's {name} part must be int or float, "
        f"got {article(type(part).__qualname__)}"
    )


def _poop_complex_from(*args: object, **kwargs: object) -> Complex:
    given = by_slot(
        "complex",
        ("real", "imag"),
        args,
        kwargs,
        built_from="at most a real and an imaginary part",
        hint="write complex(real, imag)",
    )
    # A part not given is zero: `complex(imag=2)` is `2j`.
    real = given.get(0, Int(0))
    if given.get(1) is None:
        return _whole(Int(int(bool(real))) if isinstance(real, Boolean) else real)
    # Only the first part is asked for a complex, whose own imaginary part the
    # second is added to.
    first = _part(real, "real", "__complex__", "__float__", "__index__")
    second = _part(given[1], "imaginary", "__float__", "__index__")
    if isinstance(first, complex):
        return Complex(complex(first.real, first.imag + second.real))
    return Complex(complex(first, second.real))


class _ComplexRewriter(BuiltinRewriter):
    builtin = "complex"
    call_target = "_poop_complex_from"
    name_target = "_poop_complex_cls"
    literal_type = complex
    literal_target = "_poop_complex"

    def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
        # Fold `r ± ij` literal patterns (e.g. 1+2j, 3.0-1j) into a single Complex.
        # Python parses these as BinOp instead of a single complex Constant.
        match node:
            case ast.BinOp(
                left=ast.Constant(value=int() | float() as real),
                op=ast.Add() | ast.Sub() as op,
                right=ast.Constant(value=complex() as imag),
            ):
                sign = -1 if isinstance(op, ast.Sub) else 1
                combined = complex(real, sign * imag.imag)
                return call_at("_poop_complex", [ast.Constant(value=combined)], node)
        return self.generic_visit(node)


class ComplexTransformer(BaseTransformer):
    rewriter = _ComplexRewriter
    BINDINGS = {
        "_poop_complex": Complex,
        "_poop_complex_cls": builtin_alias(Complex, _poop_complex_from, "complex"),
        "_poop_complex_from": _poop_complex_from,
    }
