# 313. A complex computes with a real operand as it is

Date: 2026-12-24

## Status

Accepted

Amends [98. Fraction is the fractions type](0098-fraction-is-the-fractions-type.md)

## Context

`complex` turned a real operand into a `complex` before computing, so its zero imaginary part took part in the product. `complex("inf") * 3` was `(inf+nanj)` where Python's is `(inf+0j)`, and `complex(1, -0.0) + 0.0` lost the sign of its zero. Turning any number into a `complex` also let `1j + Decimal(1)` answer `(1+1j)`, which Python refuses with a `TypeError`.

## Decision

- The operators of a `complex` compute with the operand's own native number, so Python's rule for a real and a complex applies.
- A `Decimal` is no operand of a `complex`, on either side. It still compares: `complex(1) == Decimal(1)` is `True`, as in Python.

## Consequences

- A program that added a `Decimal` to a `complex` now gets a `TypeError`, and converts it first.
