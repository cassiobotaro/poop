# Design

The decision, its alternatives and its consequences are ADR 120
(`doc/adr/0120-colorsys-is-an-injected-class-mirroring-the-colorsys-module.md`).
This file keeps what is specific to the change.

## 1. `Colorsys` is built like `Math`

`poop/types/colorsys_.py` holds a `@final` class `Colorsys(Object,
name="Colorsys")` with `__slots__ = ()`, a `__new__` that refuses, and its six
functions as `@staticmethod`s. `poop/transformers/colorsys_.py` holds
`NAMESPACE = {"Colorsys": Colorsys}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments and answers

Each coordinate goes through `a_number(..., real=True)`, so an `int`, a
`float` or a `bool` is taken, as Python takes them, and anything else is
refused naming the message. The three natives reach `colorsys`, and its
`tuple` comes back as a POOP `tuple` through `to_poop`, so an `int` Python
answers (`rgb_to_hsv(1, 0, 0)` answers `v` as the `1` it was given) stays an
`int`.

`colorsys` raises nothing of its own for a real input, so no refusal is
reworded.

## 3. `import colorsys`

`no_import`'s table of mirrored modules gains `colorsys`, with its sentence.
