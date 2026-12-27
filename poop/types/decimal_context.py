"""`decimal.Context` and its signal flags, as `Decimal.Context` reaches them.

A context is the state a `Decimal` operation reads: its precision, its
rounding, its exponent range and which signals trap. Python's `Context` holds
that state as attributes a program assigns (`getcontext().prec = 6`), so the
six settings are attributes here too, read and assigned as in Python. Its
operations are messages under `Context`'s names: `ctx.add(a, b)`.

`flags` and `traps` answer a live `SignalDict`, keyed by `Decimal`'s signal
classes: `ctx.traps.at_put(Decimal.Inexact, True)` arms the trap as
`ctx.traps[Inexact] = True` does.
"""

import decimal
from typing import TYPE_CHECKING, cast

from poop.types import mirrors
from poop.types._keyed import _KeyedMixin
from poop.types._mapping import given
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unequal import unequal
from poop.types._unwrap import _is_absent
from poop.types._wrappers import Wrappers
from poop.types.boolean import Boolean, to_boolean
from poop.types.decimal_signals import SIGNALS, mirror_of, native_answer
from poop.types.int import Int
from poop.types.object import Object

# circular: decimal_ imports this module
lazy from poop.types._bridge import to_poop, to_python
lazy from poop.types.decimal_ import Decimal
lazy from poop.types.list import List
lazy from poop.types.none import none
lazy from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from contextlib import AbstractContextManager

    from poop.types.none import NoneClass


_NATIVE_SIGNALS: dict[type, type[decimal.DecimalException]] = {
    mirror: cast("type[decimal.DecimalException]", mirror.__dict__["_native"])
    for mirror in SIGNALS.values()
}


def a_context(value: object, selector: str) -> decimal.Context | None:
    """The native context behind `value`, `None` for an absent one."""
    if _is_absent(value):
        return None
    if isinstance(value, Context):
        return value._value
    raise mirrors.TypeError(
        f"#{selector}'s context must be a Context, got {article(type(value).__name__)}"
    )


def a_signal(value: object, selector: str) -> type[decimal.DecimalException]:
    """The native signal behind one of `Decimal`'s signal classes."""
    native = _NATIVE_SIGNALS.get(value) if isinstance(value, type) else None
    if native is None or value is SIGNALS["DecimalException"]:
        raise mirrors.KeyError(
            f"#{selector} expects one of Decimal's signals, as in "
            f"Decimal.Inexact, got {_described(value)}"
        )
    return native


def _signal(native: type[BaseException]) -> Object:
    """A signal's mirror, as the element of a collection a program reads."""
    return cast("Object", mirror_of(native))


def _described(value: object) -> str:
    if isinstance(value, type):
        return value.__name__
    return article(type(value).__name__)


def _signals(value: object, selector: str) -> list[type] | dict[type, bool] | None:
    """`Context(flags=…, traps=…)`'s argument: a collection of signals or a dict."""
    if _is_absent(value):
        return None
    from poop.types.dict import Dict  # noqa: PLC0415 — circular: dict imports int

    if isinstance(value, Dict):
        return {
            a_signal(key, selector): bool(flag) for key, flag in value._data.items()
        }
    if isinstance(value, SignalDict):
        return {native: bool(on) for native, on in value._signals().items()}
    try:
        items = list(cast("Iterable[object]", value))
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(
            f"#{selector} expects a collection of Decimal's signals or a dict "
            f"of them, got {article(type(value).__name__)}"
        ) from None
    return [a_signal(item, selector) for item in items]


def _setting(value: object, selector: str, kind: type) -> object:
    """A context setting's native value: an `int` or a `str`, refused otherwise."""
    if _is_absent(value):
        return None
    raw = int(bool(value)) if isinstance(value, Boolean) else _faithful(value)
    if isinstance(raw, kind):
        return raw
    raise mirrors.TypeError(
        f"{selector} must be {article(kind.__name__)}, got {article(type(value).__name__)}"
    )


_SETTINGS: dict[str, type] = {
    "prec": int,
    "rounding": str,
    "Emin": int,
    "Emax": int,
    "capitals": int,
    "clamp": int,
}


def native_settings(kwargs: dict[str, object], selector: str) -> dict[str, object]:
    """`Context(...)` and `localcontext(...)`'s keywords, crossed into Python."""
    settings: dict[str, object] = {}
    for key, value in kwargs.items():
        if key in ("flags", "traps"):
            settings[key] = _signals(value, selector)
        elif key in _SETTINGS:
            settings[key] = _setting(value, key, _SETTINGS[key])
        else:
            raise mirrors.TypeError(
                f"{key!r} is not a Context setting — the settings are "
                f"{', '.join(_SETTINGS)}, flags and traps"
            )
    return settings


def _operand(value: object) -> object:
    return to_python(value)


def _op(selector: str, arity: int) -> Callable[..., object]:
    """The `Context` message `selector`, taking `arity` operands."""

    def send(self: Context, *operands: object) -> object:
        method = getattr(self._value, selector)
        return to_poop(native_answer(method, *map(_operand, operands)))

    match arity:
        case 1:

            def unary(self: Context, x: object, /) -> object:
                return send(self, x)

            message = unary
        case 2:

            def binary(self: Context, x: object, y: object, /) -> object:
                return send(self, x, y)

            message = binary
        case _:

            def ternary(self: Context, x: object, y: object, z: object, /) -> object:
                return send(self, x, y, z)

            message = ternary
    message.__name__ = message.__qualname__ = selector
    return message


def _setting_property(name: str) -> property:
    def read(self: Context) -> object:
        return to_poop(getattr(self._value, name))

    def write(self: Context, value: object) -> None:
        native_answer(
            setattr, self._value, name, _setting(value, name, _SETTINGS[name])
        )

    return property(read, write)


_CONTEXTS: Wrappers[Context] = Wrappers()


class Context(Object, name="Context"):
    """Python's `decimal.Context`: `Decimal.Context(prec=6)`."""

    __slots__ = ("__weakref__", "_value")

    def __init__(self, *args: object, **kwargs: object) -> None:
        if len(args) == 1 and isinstance(args[0], decimal.Context) and not kwargs:
            self._value = args[0]
            _CONTEXTS.keep(self._value, self)
            return
        if args:
            raise mirrors.TypeError(
                "Context takes its settings by keyword, as in Decimal.Context(prec=6)"
            )
        self._value = native_answer(
            decimal.Context, **native_settings(kwargs, "Context")
        )
        _CONTEXTS.keep(self._value, self)

    @classmethod
    def _of(cls, native: decimal.Context) -> Context:
        return _CONTEXTS.of(native, lambda: cls(native))

    prec = _setting_property("prec")
    rounding = _setting_property("rounding")
    Emin = _setting_property("Emin")
    Emax = _setting_property("Emax")
    capitals = _setting_property("capitals")
    clamp = _setting_property("clamp")

    @property
    def flags(self) -> SignalDict:
        return SignalDict(self._value, "flags")

    @property
    def traps(self) -> SignalDict:
        return SignalDict(self._value, "traps")

    def Etiny(self) -> Int:
        return Int(self._value.Etiny())

    def Etop(self) -> Int:
        return Int(self._value.Etop())

    def clear_flags(self) -> NoneClass:
        self._value.clear_flags()
        return none

    def clear_traps(self) -> NoneClass:
        self._value.clear_traps()
        return none

    def copy(self) -> Context:
        return Context(self._value.copy())

    def create_decimal(self, num: object = None, /) -> Decimal:
        if _is_absent(num):
            return Decimal(self._value.create_decimal())
        return Decimal(native_answer(self._value.create_decimal, _operand(num)))

    def create_decimal_from_float(self, f: object, /) -> Decimal:
        return Decimal(
            native_answer(self._value.create_decimal_from_float, _operand(f))
        )

    def power(self, a: object, b: object, modulo: object = None) -> Decimal:
        return Decimal(
            native_answer(
                self._value.power,
                _operand(a),
                _operand(b),
                None if _is_absent(modulo) else _operand(modulo),
            )
        )

    def radix(self) -> Decimal:
        return Decimal(self._value.radix())

    abs = _op("abs", 1)
    add = _op("add", 2)
    canonical = _op("canonical", 1)
    compare = _op("compare", 2)
    compare_signal = _op("compare_signal", 2)
    compare_total = _op("compare_total", 2)
    compare_total_mag = _op("compare_total_mag", 2)
    copy_abs = _op("copy_abs", 1)
    copy_decimal = _op("copy_decimal", 1)
    copy_negate = _op("copy_negate", 1)
    copy_sign = _op("copy_sign", 2)
    divide = _op("divide", 2)
    divide_int = _op("divide_int", 2)
    divmod = _op("divmod", 2)
    exp = _op("exp", 1)
    fma = _op("fma", 3)
    is_canonical = _op("is_canonical", 1)
    is_finite = _op("is_finite", 1)
    is_infinite = _op("is_infinite", 1)
    is_nan = _op("is_nan", 1)
    is_normal = _op("is_normal", 1)
    is_qnan = _op("is_qnan", 1)
    is_signed = _op("is_signed", 1)
    is_snan = _op("is_snan", 1)
    is_subnormal = _op("is_subnormal", 1)
    is_zero = _op("is_zero", 1)
    ln = _op("ln", 1)
    log10 = _op("log10", 1)
    logb = _op("logb", 1)
    logical_and = _op("logical_and", 2)
    logical_invert = _op("logical_invert", 1)
    logical_or = _op("logical_or", 2)
    logical_xor = _op("logical_xor", 2)
    max = _op("max", 2)
    max_mag = _op("max_mag", 2)
    min = _op("min", 2)
    min_mag = _op("min_mag", 2)
    minus = _op("minus", 1)
    multiply = _op("multiply", 2)
    next_minus = _op("next_minus", 1)
    next_plus = _op("next_plus", 1)
    next_toward = _op("next_toward", 2)
    normalize = _op("normalize", 1)
    number_class = _op("number_class", 1)
    plus = _op("plus", 1)
    quantize = _op("quantize", 2)
    remainder = _op("remainder", 2)
    remainder_near = _op("remainder_near", 2)
    rotate = _op("rotate", 2)
    same_quantum = _op("same_quantum", 2)
    scaleb = _op("scaleb", 2)
    shift = _op("shift", 2)
    sqrt = _op("sqrt", 1)
    subtract = _op("subtract", 2)
    to_eng_string = _op("to_eng_string", 1)
    to_integral = _op("to_integral", 1)
    to_integral_exact = _op("to_integral_exact", 1)
    to_integral_value = _op("to_integral_value", 1)
    to_sci_string = _op("to_sci_string", 1)

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, Context):
            return unequal(other)
        return to_boolean(self._value is other._value)

    def __hash__(self) -> int:
        return id(self._value)

    def __str__(self) -> str:
        return _without_module(repr(self._value))


def _without_module(text: str) -> str:
    """CPython's `repr` of a context, its signals named as a program names them."""
    return text.replace("<class 'decimal.", "Decimal.").replace("'>", "")


class SignalDict(_KeyedMixin, Object, name="SignalDict"):
    """A context's `flags` or `traps`: each signal, and whether it is set.

    It holds the context, not CPython's signal dict: that dict points into
    its context's memory without keeping the context alive, so a dict read
    off a context nothing else holds would answer whatever is left there.
    """

    __slots__ = ("_context", "_which")

    def __init__(self, context: decimal.Context, which: str) -> None:
        self._context = context
        self._which = which

    def _signals(self) -> dict[type[decimal.DecimalException], bool]:
        return cast(
            "dict[type[decimal.DecimalException], bool]",
            getattr(self._context, self._which),
        )

    def at(self, signal: type, /) -> Boolean:
        return to_boolean(self._signals()[a_signal(signal, "at")])

    def at_put(self, signal: type, flag: Boolean, /) -> SignalDict:
        self._signals()[a_signal(signal, "at_put")] = bool(flag)
        return self

    def get(self, signal: object, default: object = None, /) -> object:
        if self.includes(signal):
            return self.at(cast("type", signal))
        return none if default is None else default

    def includes(self, signal: object, /) -> Boolean:
        return to_boolean(signal in _NATIVE_SIGNALS and signal in self.keys())

    def len(self) -> Int:
        return Int(len(self._signals()))

    def update(self, other: object = None, /) -> NoneClass:
        for signal, flag in given(other, {}, "update"):
            self.at_put(cast("type", signal), cast("Boolean", flag))
        return none

    def keys(self) -> List:
        return List(*(_signal(native) for native in self._signals()))

    def values(self) -> List:
        return List(*(to_boolean(on) for on in self._signals().values()))

    def items(self) -> List:
        return List(
            *(
                Tuple(_signal(native), to_boolean(on))
                for native, on in self._signals().items()
            )
        )

    def __str__(self) -> str:
        pairs = ", ".join(
            f"Decimal.{native.__name__}: {on}" for native, on in self._signals().items()
        )
        return "{" + pairs + "}"


def localcontext_manager(ctx: object, kwargs: dict[str, object]) -> object:
    """`decimal.localcontext`, as a context manager `With` enters."""
    native = a_context(ctx, "localcontext")
    settings = native_settings(kwargs, "localcontext")
    return _LocalContext(native_answer(decimal.localcontext, native, **settings))


class _LocalContext(Object, name="localcontext"):
    """What `Decimal.localcontext()` answers: entered by `With`, it answers a `Context`."""

    __slots__ = ("_value",)

    def __init__(self, value: AbstractContextManager[decimal.Context]) -> None:
        self._value = value

    def __enter__(self) -> Context:
        return Context._of(self._value.__enter__())

    def __exit__(self, *exc: object) -> None:
        self._value.__exit__(None, None, None)
