# 314. Cmath and Colorsys take a Decimal and a Fraction

Date: 2026-12-24

## Status

Accepted

Amends [116. Colorsys is an injected class mirroring the colorsys module](0116-colorsys-is-an-injected-class-mirroring-the-colorsys-module.md)

Amends [148. Cmath is an injected class mirroring the cmath module](0148-cmath-is-an-injected-class-mirroring-the-cmath-module.md)

Amends [247. Math and Statistics take decimals and fractions](0247-math-and-statistics-take-decimals-and-fractions.md)

## Context

ADR 247 made a `Decimal` and a `Fraction` real numbers for `Math` and `Statistics`. `Cmath` and `Colorsys` still refused both: `Cmath.sqrt(Fraction(1, 4))` answered `#sqrt expects a number, got a Fraction`, where Python's is `(0.5+0j)`.

## Decision

- `Cmath` and `Colorsys` hand a `Decimal` and a `Fraction` to Python's function as Python's own, and answer the kind it answers.
- `colorsys` scales by `float`s, which a `Decimal` refuses. That stays a `TypeError`, in POOP's words: `#rgb_to_hsv cannot compute a Decimal with a float`.

## Consequences

- `Colorsys.rgb_to_hsv` of three `Fraction`s answers `v` as a `Fraction`, as in Python.
