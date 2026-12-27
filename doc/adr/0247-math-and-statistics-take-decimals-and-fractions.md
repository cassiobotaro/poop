# 247. Math and Statistics take decimals and fractions

Date: 2026-12-13

## Status

Accepted

Amends [94. Math is an injected class mirroring the math module](0094-math-is-an-injected-class-mirroring-the-math-module.md)

Amends [96. Statistics is an injected class mirroring the statistics module](0096-statistics-is-an-injected-class-mirroring-the-statistics-module.md)

Amended by [314. Cmath and Colorsys take a Decimal and a Fraction](0314-cmath-and-colorsys-take-a-decimal-and-a-fraction.md)

Amended by [340. An argument takes every kind Python takes](0340-an-argument-takes-every-kind-python-takes.md)

## Context

`Math` and `Statistics` took an `int`, a `float` or a `bool` where Python's functions take a real number, and refused a `Decimal` or a `Fraction`: `Math.sqrt(Decimal("2"))` answered `#sqrt expects a real number, got a Decimal`. Python's `math` takes any number with a `__float__`, and `statistics` keeps a `Decimal`'s or a `Fraction`'s kind: `statistics.mean([Decimal("1.5"), Decimal("2.5")])` is `Decimal('2')`.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals.

## Decision

- Where `Math` and `Statistics` take a real number, a `Decimal` and a `Fraction` are real numbers, handed to Python's function as Python's own `Decimal` and `Fraction`.
- The answer keeps the kind Python's function answers: `Math.floor(Fraction(7, 2))` is the `int` `3`, `Math.prod([Fraction(1, 2), Fraction(2, 3)])` the `Fraction` `1/3`, `Statistics.mean` of decimals a `Decimal`, `Statistics.stdev` of fractions a `float`.
- A `Decimal` and a `Fraction` in one collection are refused with Python's sentence, `don't know how to coerce …`.

## Consequences

- A `str` is still refused in POOP's words: `#sqrt expects a real number, got a str`.
