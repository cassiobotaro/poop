# Proposal

## Why

A POOP program has no exact decimal arithmetic. `0.1 + 0.2` is a `float`, and
money, rates and anything a person counts in tenths need Python's `decimal`,
which `import` cannot reach (ADR 9). `decimal` is not a bag of functions like
`math`: its heart is a numeric type, `Decimal`, with its own methods, plus the
contexts that set precision and rounding and the signals that report what an
operation lost.

The project owner chose the shape: one injected name, `Decimal`, that is both
the type (`Decimal("1.10")`) and the holder of the module's other names
(`Decimal.ROUND_HALF_UP`, `Decimal.getcontext()`), as a program spells them
after `from decimal import Decimal`. A context's settings are attributes a
program reads and assigns, as in Python (`Decimal.getcontext().prec = 6`).

## What Changes

- **`Decimal` is injected into every program**, beside `Try`, `With`,
  `Async`, `AsyncWith` and `Math`. `Decimal(value="0", context=None)` builds
  from a `str`, an `int`, a `bool`, a `float`, a `(sign, digits, exponent)`
  tuple or another `Decimal`; `Decimal.from_float` and `Decimal.from_number`
  as in Python.
- **A value answers every method of Python's `Decimal`**, under its name and
  with its parameters (`quantize`, `sqrt`, `is_nan`, `normalize`, `fma`, …),
  plus the builtins it has a slot for: `abs`, `round`, `divmod`, `pow`,
  `floor`, `ceil`, `trunc`, and `int(d)`, `float(d)`, `"{:.2f}".format(d)`.
  `negated()` stands for unary minus, as on every number.
- **Operators follow CPython**: a `Decimal` mixes with an `int` and a `bool`
  and answers a `Decimal`; arithmetic with a `float` is a `TypeError`.
  Comparison and equality span `int`, `bool`, `float` and `Decimal`
  (`Decimal("0.5") == 0.5`), and an integral `Decimal` hashes as its `int`.
- **The module's names are on the class**: the eight `ROUND_` constants and
  `MAX_PREC`, `MAX_EMAX`, `MIN_EMIN`, `MIN_ETINY`, `IEEE_CONTEXT_MAX_BITS`,
  `SPEC_VERSION`, `HAVE_THREADS`, `HAVE_CONTEXTVAR` as attributes; `Context`,
  `DefaultContext`, `BasicContext`, `ExtendedContext`; `getcontext()`,
  `setcontext(ctx)`, `localcontext(ctx=None, **settings)` (entered with
  `With`) and `IEEEContext(bits)` as messages.
- **A `Context`** has `prec`, `rounding`, `Emin`, `Emax`, `capitals` and
  `clamp` as attributes a program assigns, `flags` and `traps` as a live
  `SignalDict` (`traps.at_put(Decimal.Inexact, True)`), and every method of
  Python's `Context` as a message (`ctx.divide(1, 7)`).
- **The fourteen signals are mirrored** under Python's names and tree and
  reached as `Decimal.InvalidOperation`, `Decimal.DivisionByZero`, …, so
  `except_(Decimal.DivisionByZero, …)` and `except_(ZeroDivisionError, …)`
  both catch `Decimal(1) / 0`. Their sentences say what happened instead of
  listing class objects: `DivisionByZero: division by zero`.
- **`import decimal`** is refused with `import is forbidden — decimal is
  already in scope as Decimal, as in Decimal("1.10")`.

## Capabilities

### New Capabilities

- `decimal-type`: the `Decimal` value, its class-side module names, `Context`
  and the signals.

### Modified Capabilities

- `no-import-validator`: the sentence names `Decimal`, and importing
  `decimal` names it.

## Impact

- New `poop/types/decimal_.py`, `decimal_context.py`, `decimal_signals.py`
  and `poop/transformers/decimal_.py`; `_registry.py`, `_bridge.py`, the
  `int` and `float` converters and `no_import.py` touched; `exceptions.py`
  exposes the mirror builder.
- ADR 97. README, MIGRATION and AGENTS name the sixth injected name.
