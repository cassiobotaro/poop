# 98. Fraction is the fractions type

Date: 2026-12-07

## Status

Accepted

Amended by [114. A Python attribute is an attribute](0114-a-python-attribute-is-an-attribute.md)

Amended by [313. A complex computes with a real operand as it is](0313-a-complex-computes-with-a-real-operand-as-it-is.md)

## Context

A POOP program has no exact rational arithmetic, and `import fractions` is refused (ADR 9). Python's `fractions` module has one public name, `Fraction`, a numeric type with a handful of methods and properties of its own.

ADR 97 settled the shape for `decimal`: the type is injected under its own name and its class carries whatever else the module holds. The project owner asked for `fractions` in the same shape.

## Decision

`Fraction` is injected into every program beside `Try`, `With`, `Async`, `AsyncWith`, `Math` and `Decimal`. It is the whole of `fractions`: the class of rational values, built as Python's is (`Fraction(3, 4)`, `Fraction("3/4")`, `Fraction(0.5)`, `Fraction(Decimal("1.25"))`) and through `from_float`, `from_decimal` and `from_number`.

A value answers Python's `Fraction` methods as messages. Its properties `numerator`, `denominator`, `real` and `imag` are messages, as ADR 39 makes them on `int`: `Fraction(3, 4).numerator()`. The builtins it has a slot for are messages too (`abs`, `round`, `divmod`, `pow`, `floor`, `ceil`, `trunc`), with `negated()` for unary minus.

Operators follow CPython's numeric tower: with an `int` or a `bool` a `Fraction` answers a `Fraction`, with a `float` a `float`, with a `complex` a `complex`; a `Decimal` operand is a `TypeError`. Comparison is exact against every real number.

Refusals follow ADR 38. CPython's sentences that name a call or a dunder protocol are reworded: `Fraction("abc")` is `'abc' is not a valid Fraction`, `Fraction(1, 0)` is `a Fraction's denominator cannot be zero`.

## Consequences

- `import fractions` is answered with `import is forbidden — fractions is already in scope as Fraction, as in Fraction(3, 4)`.
- A program has a seventh injected name.
- `Int` and `Float` keep answering `NotImplemented` for an operand they do not know, so `1 + Fraction(1, 2)` and `0.5 + Fraction(1, 2)` reach `Fraction`'s reflected operators with no change to either.
