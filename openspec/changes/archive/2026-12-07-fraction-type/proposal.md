# Proposal

## Why

A POOP program has no exact rational arithmetic: `1 / 3` is a `float`, and
`import fractions` is refused (ADR 9). The project owner asked for `fractions`
in the shape ADR 97 gave `decimal`: the type injected under its own name.

## What Changes

- **`Fraction` is injected into every program**, beside `Try`, `With`,
  `Async`, `AsyncWith`, `Math` and `Decimal`. It is the whole of `fractions`,
  whose only public name it is. `Fraction(numerator=0, denominator=None)`
  builds from an `int`, a `bool`, a `Fraction`, a `float`, a `Decimal` or
  text; `from_float`, `from_decimal` and `from_number` as in Python.
- **A value answers Python's `Fraction` methods** (`limit_denominator`,
  `is_integer`, `as_integer_ratio`, `conjugate`), its properties as messages
  (`numerator()`, `denominator()`, `real()`, `imag()`), and the builtins it has
  a slot for: `abs`, `round`, `divmod`, `pow`, `floor`, `ceil`, `trunc`,
  `negated`; `int(f)`, `float(f)`, `"{:.3f}".format(f)`.
- **Operators follow CPython**: with an `int` or a `bool` a `Fraction`, with a
  `float` a `float`, with a `complex` a `complex`; with a `Decimal` a
  `TypeError`. Comparison is exact across the real numbers.
- **`import fractions`** is refused with `import is forbidden — fractions is
  already in scope as Fraction, as in Fraction(3, 4)`.

## Capabilities

### New Capabilities

- `fraction-type`: the `Fraction` value.

### Modified Capabilities

- `no-import-validator`: the sentence names `Fraction`, and importing
  `fractions` names it.

## Impact

- New `poop/types/fraction.py` and `poop/transformers/fraction.py`;
  `_registry.py`, `_bridge.py`, the `int` and `float` converters and
  `no_import.py` touched.
- ADR 98. README, MIGRATION and AGENTS name the seventh injected name.
