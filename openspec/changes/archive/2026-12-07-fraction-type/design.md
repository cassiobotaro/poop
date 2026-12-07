# Design

The decision is ADR 98 (`doc/adr/0098-fraction-is-the-fractions-type.md`),
which follows ADR 97's shape. This file keeps what is specific to the change.

## 1. Built as `Decimal` is

`poop/types/fraction.py` holds `class Fraction(_NumericCompareMixin, Object,
name="Fraction")`, bound by `poop/transformers/fraction.py` as
`{"Fraction": Fraction}`. Its `__init__` takes a native `fractions.Fraction`
or what a program writes.

## 2. Operators hand CPython the native operand

`_operand` answers the native behind an `int`, a `bool`, a `Fraction`, a
`float` or a `complex`, and `None` for anything else, a `Decimal` included, so
the operator answers `NotImplemented` and CPython raises its `TypeError`. The
answer crosses back through `to_poop`, which knows `fractions.Fraction`, so a
`float` answer is a `Float` and a `complex` one a `Complex`.

## 3. Comparison through the mixin

`_order_value` answers the native `Fraction`, which CPython compares exactly
with an `int`, a `float` and a `Decimal`.
