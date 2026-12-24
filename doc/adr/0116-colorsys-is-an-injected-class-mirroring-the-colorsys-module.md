# 116. Colorsys is an injected class mirroring the colorsys module

Date: 2026-12-08

## Status

Accepted

Amended by [314. Cmath and Colorsys take a Decimal and a Fraction](0314-cmath-and-colorsys-take-a-decimal-and-a-fraction.md)

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. A POOP program that turns a colour from RGB into HSV, HLS or YIQ writes the conversion by hand, and `import colorsys` is refused (ADR 9).

The project owner asked for `colorsys` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `float` and `tuple` have no colour conversion, so the functions cannot be messages of a number or of a triple.

## Decision

`Colorsys` is injected into every program beside the other injected classes. It has no instances.

Every name in Python 3.15's `colorsys.__all__` is a message of the class, under that name and with `colorsys`'s parameters: `rgb_to_yiq`, `yiq_to_rgb`, `rgb_to_hls`, `hls_to_rgb`, `rgb_to_hsv` and `hsv_to_rgb`. Each takes three real numbers, an `int`, a `float` or a `bool` as in Python, and answers a POOP `tuple` of what `colorsys` answers, each element of the kind `colorsys` answered it: `Colorsys.rgb_to_hsv(1, 0, 0)` is `(0.0, 1.0, 1)`, as in Python.

`ONE_THIRD`, `ONE_SIXTH` and `TWO_THIRD` are not mirrored. They are globals the conversions use, outside `__all__`, and `Math` answers the fractions a program needs.

A coordinate of another kind is refused in POOP's words, naming the message (`#rgb_to_hsv expects a real number, got a str`), as ADR 38 asks.

## Consequences

- `import colorsys` is answered with `import is forbidden — colorsys is already in scope as Colorsys, as in Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)`. The general sentence lists `Colorsys` among the injected names.
- A program's own class named `Colorsys` is refused as a shadow of an injected name.
- `tests/test_types/test_colorsys.py` holds `Colorsys` to `colorsys.__all__`: a function a later Python adds fails it until `Colorsys` answers it.
