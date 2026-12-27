import operator
from typing import SupportsIndex, cast

from poop.transformers._arity import by_slot
from poop.transformers.base import BaseTransformer, BuiltinRewriter
from poop.types import mirrors
from poop.types._alias import builtin_alias
from poop.types._conversion import slot_value
from poop.types._message import past_the_digit_limit
from poop.types._raw import BUFFERS, _faithful
from poop.types._sentinel import MISSING
from poop.types.boolean import Boolean
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.decimal_ import Decimal
from poop.types.float import Float
from poop.types.fraction import Fraction
from poop.types.int import Int
from poop.types.string import Str

# startup: neither is needed until a program converts one
lazy from poop.types.ipaddress_ import _Address
lazy from poop.types.uuid_ import UUID


def _parsed(value: Str | Bytes | ByteArray, base: int | None) -> Int:
    """`int(text)` / `int(text, base)`, reworded. `bytes` are text to `int`, as in Python.

    CPython answers `invalid literal for int() with base 10: 'abc'` — a Python
    call, plus a base the reader never passed — and `int() base must be >= 2
    and <= 36, or 0`, naming the same call again.

    The base is checked here rather than read back out of CPython's message:
    that message says `base` too, so telling the two failures apart by their
    text would make `int("abc")` answer the base's error.
    """
    if base is not None and base != 0 and not 2 <= base <= 36:
        raise mirrors.ValueError("int base must be 0, or between 2 and 36")
    try:
        return Int(int(value._value, 10 if base is None else base))
    except ValueError as exc:
        if past_the_digit_limit(str(exc)) is not None:
            # The text is a valid int with too many digits, not an invalid
            # one. Raised as it came: `poop_message` words the limit.
            raise
        in_base = "" if base is None else f" in base {base}"
        raise mirrors.ValueError(
            f"{_quoted(value._value)} is not a valid int{in_base}"
        ) from None


# As much of an invalid text as its refusal quotes. CPython cuts its own quote
# at 200 characters; a whole text of thousands buries the sentence.
_QUOTED = 200


def _quoted(text: str | bytes | bytearray) -> str:
    if len(text) <= _QUOTED:
        return repr(text)
    return f"{text[:_QUOTED]!r}…"


def _from_wrapper(value: object, base: int | None) -> Int:
    """`int(value)` for what POOP's own classes convert, or its refusal."""
    match value:
        case None:
            return Int(0)
        case Int():
            return Int(value._value)
        case Float():
            return Int(int(value._value))
        case Str() | Bytes() | ByteArray():
            return _parsed(value, base)
        case _ if base is None and isinstance(raw := _faithful(value), BUFFERS):
            return _parsed(Bytes(bytes(raw)), None)
        # CPython's int(True) -> 1 / int(False) -> 0 (the flag-to-number
        # bridge). Boolean is kept out of *implicit* arithmetic, but
        # explicit conversion is sanctioned (like str(True)).
        # After the text: matching `UUID` or `_Address` loads its module.
        case Boolean() | Decimal() | Fraction() | UUID() | _Address():
            return Int(int(value))
        case _:
            raise mirrors.TypeError(f"cannot convert {type(value).__qualname__} to int")


def _radix(base: object) -> int:
    """Any value that stands for an index, a program's own among them."""
    raw = _faithful(base)
    if not isinstance(raw, SupportsIndex):
        raise mirrors.TypeError(f"base must be int, got {type(base).__qualname__}")
    return operator.index(raw)


def _poop_int_from(*args: object, **kwargs: object) -> Int:
    given = by_slot(
        "int",
        (None, "base"),
        args,
        kwargs,
        built_from="at most a value and a base",
        hint="write a literal for a value",
    )
    value, base = given.get(0), given.get(1)
    if base is not None and not isinstance(value, (Str, Bytes, ByteArray)):
        # Mirror CPython: a base is meaningful only when parsing a string.
        # int(10, 2) / int(3.5, 2) / int(True, 2) all raise TypeError there;
        # silently dropping the base would diverge from the language.
        raise mirrors.TypeError("a base applies only to text")
    radix = None if base is None else _radix(base)
    kind = type(value)
    # Spelled out for speed: a class's `__module__`, which `slot_value` reads,
    # costs a fifth of a whole conversion.
    if kind is Int:
        return cast("Int", value)
    if base is None and not (kind is Str or kind is Float):
        own = slot_value(value, "__int__", "__index__")
        if own is not MISSING:
            return Int(own)
    return _from_wrapper(value, radix)


class _IntRewriter(BuiltinRewriter):
    builtin = "int"
    call_target = "_poop_int_from"
    name_target = "_poop_int_cls"
    literal_type = int
    literal_target = "_poop_int"


class IntTransformer(BaseTransformer):
    rewriter = _IntRewriter
    BINDINGS = {
        "_poop_int": Int,
        "_poop_int_cls": builtin_alias(Int, _poop_int_from, "int"),
        "_poop_int_from": _poop_int_from,
    }
