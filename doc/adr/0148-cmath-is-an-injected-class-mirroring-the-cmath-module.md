# 148. Cmath is an injected class mirroring the cmath module

Date: 2026-12-08

## Status

Accepted

Amended by [314. Cmath and Colorsys take a Decimal and a Fraction](0314-cmath-and-colorsys-take-a-decimal-and-a-fraction.md)

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. `Math.sqrt(-1)` is refused with `math domain error`, as in Python, and a POOP program that needs the root of a negative number, or a complex number's phase and modulus, has no other spelling: `import cmath` is refused (ADR 9).

The project owner asked for `cmath` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `complex` has `conjugate`, `real` and `imag`, and no `sqrt`, `phase` or `polar`, so the functions cannot be messages of a number.

## Decision

`Cmath` is injected into every program beside the other injected classes. It has no instances.

- Every public name of Python 3.15's `cmath` is mirrored under its own name. `pi`, `e`, `tau`, `inf` and `nan` are `float` attributes, and `infj` and `nanj` `complex` ones, as in Python.
- The functions are messages of the class with `cmath`'s parameters. Each takes an `int`, a `float`, a `bool` or a `complex`. `exp`, `log`, `log10`, `sqrt` and the trigonometric and hyperbolic functions answer a `complex`; `phase` a `float`; `polar` a `tuple` of two `float`s; `rect` a `complex`; `isfinite`, `isinf`, `isnan` and `isclose` a `bool`.
- `rect`'s modulus and angle and `isclose`'s tolerances are real numbers, as `cmath` requires.

A number of another kind is refused in POOP's words, naming the message (`#sqrt expects a number, got a str`), as ADR 38 asks. `cmath`'s own sentences, `math domain error` and `math range error`, name no construct POOP forbids and pass through, raised as the `ValueError` and `OverflowError` mirrors `except_` catches.

## Consequences

- `import cmath` is answered with `import is forbidden — cmath is already in scope as Cmath, as in Cmath.sqrt(-1)`. The general sentence lists `Cmath` among the injected names.
- A program's own class named `Cmath` is refused as a shadow of an injected name.
- `tests/test_types/test_cmath.py` holds `Cmath` to `dir(cmath)`: a name a later Python adds fails it until `Cmath` answers it.
