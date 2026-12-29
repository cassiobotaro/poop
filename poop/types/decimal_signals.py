"""`decimal`'s signals, mirrored, and the guard every `decimal` call runs through.

CPython raises a signal as its class with a list of classes for its message:
`decimal.DivisionByZero: [<class 'decimal.DivisionByZero'>]`, a sentence that
names Python's module and its class objects. Each signal is mirrored as the
builtins are (ADR 34, 35), under its first POOP parent, and a raised one is
re-raised as its mirror with a sentence saying what happened. The mirrors are
not names a program writes: they are reached as `Decimal.DivisionByZero`, as
`decimal.DivisionByZero` is reached in Python, so they stay out of `MIRRORS`.
"""

import decimal
from typing import TYPE_CHECKING

from poop.types import mirrors
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types.exceptions import MIRRORS, module_mirror

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.exceptions import Mirror, MirrorName


# Each native under the mirror of its first parent, in an order that builds a
# parent before its children.
_SIGNALS: tuple[tuple[type[ArithmeticError], type[BaseException]], ...] = (
    (decimal.DecimalException, ArithmeticError),
    (decimal.Clamped, decimal.DecimalException),
    (decimal.InvalidOperation, decimal.DecimalException),
    (decimal.ConversionSyntax, decimal.InvalidOperation),
    (decimal.DivisionImpossible, decimal.InvalidOperation),
    (decimal.DivisionUndefined, decimal.InvalidOperation),
    (decimal.InvalidContext, decimal.InvalidOperation),
    (decimal.DivisionByZero, decimal.DecimalException),
    (decimal.Inexact, decimal.DecimalException),
    (decimal.Rounded, decimal.DecimalException),
    (decimal.Subnormal, decimal.DecimalException),
    (decimal.Overflow, decimal.Inexact),
    (decimal.Underflow, decimal.Inexact),
    (decimal.FloatOperation, decimal.DecimalException),
)

_MIRRORS: dict[type[BaseException], type[Mirror]] = {
    ArithmeticError: MIRRORS["ArithmeticError"],
}
# The other parents of the signals that have several.
_ALSO: dict[type[BaseException], tuple[MirrorName | type[BaseException], ...]] = {
    decimal.DivisionByZero: ("ZeroDivisionError",),
    decimal.DivisionUndefined: ("ZeroDivisionError",),
    decimal.FloatOperation: ("TypeError",),
    decimal.Overflow: (decimal.Rounded,),
    decimal.Underflow: (decimal.Rounded, decimal.Subnormal),
}
for _native, _parent in _SIGNALS:
    _MIRRORS[_native] = module_mirror(
        _native,
        _MIRRORS[_parent],
        also=tuple(
            other if isinstance(other, str) else _MIRRORS[other]
            for other in _ALSO.get(_native, ())
        ),
    )

SIGNALS: dict[str, type[Mirror]] = {
    native.__name__: _MIRRORS[native] for native, _ in _SIGNALS
}

# What each condition says, in place of CPython's list of class objects.
_SENTENCES: dict[type[BaseException], str] = {
    decimal.Clamped: "the exponent was clamped to fit the context",
    decimal.InvalidOperation: "the operation is invalid for these operands",
    decimal.ConversionSyntax: "the text is not a valid Decimal",
    decimal.DivisionImpossible: (
        "the integer quotient has more digits than the context's precision"
    ),
    decimal.DivisionUndefined: "zero divided by zero is undefined",
    decimal.InvalidContext: "the context is invalid",
    decimal.DivisionByZero: "division by zero",
    decimal.Inexact: "the result was rounded and is inexact",
    decimal.Rounded: "the result was rounded",
    decimal.Subnormal: "the result is subnormal",
    decimal.Overflow: "the result's exponent is above the context's Emax",
    decimal.Underflow: "the result's exponent is below the context's Emin",
    decimal.FloatOperation: "a float was mixed with a Decimal",
}

_ROUNDING = "valid values for rounding are"


def mirror_of(native: type[BaseException]) -> type[Mirror]:
    return _MIRRORS[native]


def _condition(exc: decimal.DecimalException) -> type[BaseException]:
    """The condition `exc` reports: the first class of its list, else its own."""
    listed = exc.args[0] if exc.args else None
    if isinstance(listed, list) and listed and isinstance(listed[0], type):
        return listed[0]
    return type(exc)


def native_answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with whatever `decimal` raises re-raised as a mirror.

    A signal becomes its own mirror, worded by the condition it reports; a
    `TypeError` or `ValueError` keeps CPython's sentence, which names a kind
    or a range and no construct, save the rounding refusal, reworded to the
    spelling a program has.
    """
    try:
        return fn(*args, **kwargs)
    except decimal.DecimalException as exc:
        reraise_programs_own(exc)
        condition = _condition(exc)
        sentence = _SENTENCES.get(condition, _SENTENCES[decimal.InvalidOperation])
        raise _MIRRORS[type(exc)](sentence) from None
    except TypeError as exc:
        reraise_programs_own(exc)
        if str(exc).startswith(_ROUNDING):
            raise mirrors.TypeError(
                "rounding must be one of Decimal's ROUND_ constants, "
                "as in Decimal.ROUND_HALF_UP"
            ) from None
        raise mirrors.TypeError(str(exc)) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None
    except KeyError as caught:
        # `invalid signal dict`: a dict of flags or traps names every signal.
        reraise_programs_own(caught)
        raise mirrors.KeyError(
            "a dict of flags or traps must name every one of Decimal's signals"
        ) from None
    except OverflowError as exc:
        reraise_programs_own(exc)
        raise mirrors.OverflowError(str(exc)) from None
