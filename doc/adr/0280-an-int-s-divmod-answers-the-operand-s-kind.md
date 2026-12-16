# 280. An int's divmod answers the operand's kind

Date: 2026-12-14

## Status

Accepted

Amends [39. Substitutes mirror the full builtin signature; accessors are methods](0039-substitutes-mirror-the-full-builtin-signature-accessors-are-methods.md)

## Context

`a.divmod(b)` stands for `divmod(a, b)` (ADR 39). `Int.__divmod__` took any number of the numeric tower and divided it with Python's `divmod`, then wrapped both halves as `Int`. A `Decimal` or a `Fraction` lost its kind: `(7).divmod(Decimal("2.5"))` answered `(2, 2.0)` and `(7).divmod(Fraction(1, 2))` answered `(14, 0)`, where Python answers `(Decimal('2'), Decimal('2.0'))` and `(14, Fraction(0, 1))`. `True.divmod(Decimal("2"))`, which goes through `Int`, did the same. `Int.divmod` raised on `NotImplemented` and never asked the operand's `__rdivmod__`, which `Decimal` and `Fraction` both define.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements.

## Decision

- `Int.__divmod__` divides only an `Int`, a `Boolean` and a `Float`, and answers `NotImplemented` for any other number.
- `Int.divmod` asks the operand's `__rdivmod__` when `__divmod__` declines, as `Int.pow` asks `__rpow__`, and refuses as before when neither answers.

## Consequences

- `(7).divmod(Decimal("2.5"))`, `(7).divmod(Fraction(1, 2))` and `True.divmod(Decimal("2"))` answer what Python's `divmod` answers.
- A program's own number class that defines `__rdivmod__` is divided by its own rule.
