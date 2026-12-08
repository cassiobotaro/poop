# Design

The decision, its alternatives and its consequences are ADR 232
(`doc/adr/0232-quopri-is-an-injected-class-mirroring-the-quopri-module.md`). This file keeps what is specific to the change.

## 1. `Quopri` is built like `Math`

`poop/types/quopri_.py` holds a `@final` class `Quopri(Object, name="Quopri")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's functions as
`@staticmethod`s. `poop/transformers/quopri_.py` holds
`NAMESPACE = {"Quopri": Quopri}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments and answers

Each argument is guarded through the helpers in `poop/types/_argument.py`, so
a wrong kind is refused naming the message, and each answer comes back as a
POOP value. A failure the module raises keeps its own sentence when it names
no construct POOP forbids (ADR 38); only its class becomes the mirror
`except_` catches.

## 3. `import quopri`

`no_import`'s table of mirrored modules gains `quopri`, with its sentence.
