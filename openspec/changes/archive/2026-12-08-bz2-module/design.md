# Design

The decision, its alternatives and its consequences are ADR 214
(`doc/adr/0214-bz2-is-an-injected-class-mirroring-the-bz2-module.md`). This file keeps what is specific to the change.

## 1. `Bz2` is built like `Math`

`poop/types/bz2_.py` holds a `@final` class `Bz2(Object, name="Bz2")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's functions as
`@staticmethod`s. `poop/transformers/bz2_.py` holds
`NAMESPACE = {"Bz2": Bz2}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments and answers

Each argument is guarded through the helpers in `poop/types/_argument.py`, so
a wrong kind is refused naming the message, and each answer comes back as a
POOP value. A failure the module raises keeps its own sentence when it names
no construct POOP forbids (ADR 38); only its class becomes the mirror
`except_` catches.

## 3. `import bz2`

`no_import`'s table of mirrored modules gains `bz2`, with its sentence.
