# 97. Decimal is the decimal type and carries the decimal module

Date: 2026-12-07

## Status

Accepted

Amended by [320. isocalendar and as_tuple answer named tuples](0320-isocalendar-and-as-tuple-answer-named-tuples.md)

Amended by [341. What Python walks is walked in POOP too](0341-what-python-walks-is-walked-in-poop-too.md)

## Context

A POOP program has no exact decimal arithmetic: `0.1 + 0.2` is a `float`, and `import decimal` is refused (ADR 9). ADR 94 mirrored `math` as an injected class with no instances. `decimal` is a different shape: most of it is one numeric type, `Decimal`, with about sixty methods of its own, and the rest is the state its operations read (contexts, with precision, rounding and traps) and the signals they raise.

Three shapes were weighed. One name, `Decimal`, that is the type and also holds the module's other names on its class side: `Decimal("1.10")`, `Decimal.ROUND_HALF_UP`, `Decimal.getcontext()`. The module mirrored faithfully as `Math` is, with the type inside it: `Decimal.Decimal("1.10")`. Or the type alone, with no contexts and the rounding passed as text. The first is how a program spells `decimal` after `from decimal import Decimal`, injects one name, and costs a class that holds names Python's own `Decimal` class does not. The second is verbose and names a module POOP has no other trace of. The third cannot set a precision.

A context's settings are attributes in Python (`getcontext().prec = 6`), state a program assigns. ADR 39 made POOP's accessors messages, and `tests/test_cloak.py` refuses a public `@property`.

The project owner chose one name, and the settings as attributes, as in Python.

## Decision

`Decimal` is injected into every program beside `Try`, `With`, `Async`, `AsyncWith` and `Math`. It is the class of decimal values: `Decimal(value, context)` builds one from what Python's constructor takes, and a value answers every public method of Python's `Decimal` under its name and parameters, plus the builtins it has a slot for as messages (`abs`, `round`, `divmod`, `pow`, `floor`, `ceil`, `trunc`) and `negated()`.

Operators follow CPython: a `Decimal` combines with a `Decimal`, an `int` or a `bool`, and a `float` operand is a `TypeError`; comparison spans every real number.

The class also holds the rest of `decimal`: its constants as attributes (`Decimal.ROUND_HALF_UP`), its functions as messages (`Decimal.getcontext()`, `Decimal.localcontext(prec=3)`, entered with `With`), and `Context`, the three predefined contexts and the fourteen signals as attributes.

A `Context`'s `prec`, `rounding`, `Emin`, `Emax`, `capitals` and `clamp` are attributes a program reads and assigns, and `flags` and `traps` answer a live `SignalDict`. These are the one exception to ADR 39: they are state a program sets, as Python spells it. Every method of Python's `Context` is a message.

The signals are mirrored as ADR 34 and 35 mirror the builtins, under Python's names and tree, and reached as `Decimal.DivisionByZero` rather than as bare names, as `decimal.DivisionByZero` is in Python. A raised signal says what happened (`division by zero`, `the result was rounded and is inexact`) instead of CPython's list of class objects.

## Consequences

- `import decimal` is answered with `import is forbidden — decimal is already in scope as Decimal, as in Decimal("1.10")`.
- A program has a sixth injected name, and `Decimal` answers messages on its class side that Python's `Decimal` class does not.
- `as_tuple` answers a plain tuple: POOP has no named tuple, so its fields are read by position.
- `except_(ZeroDivisionError, …)` catches `Decimal(1) / 0`, since the mirror descends from the native and the native from `ZeroDivisionError`.
- `Context` is listed in `tests/test_cloak.py` as the one class with public properties.
