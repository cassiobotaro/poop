# Design

The decision, its alternatives and its consequences are ADR 233
(`doc/adr/0233-reprlib-is-an-injected-class-mirroring-part-of-the-reprlib-module.md`). This file keeps what is specific to the change.

## 1. `Reprlib` is built like `Math`

`poop/types/reprlib_.py` holds a `@final` class `Reprlib(Object, name="Reprlib")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's functions as
`@staticmethod`s. `poop/transformers/reprlib_.py` holds
`NAMESPACE = {"Reprlib": Reprlib}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments and answers

Each argument is guarded through the helpers in `poop/types/_argument.py`, so
a wrong kind is refused naming the message, and each answer comes back as a
POOP value. A failure the module raises keeps its own sentence when it names
no construct POOP forbids (ADR 38); only its class becomes the mirror
`except_` catches.

`Reprlib.repr` is answered by `Reprlib`'s metaclass, as `Operator.not_` is,
since every class answers `repr()` class-side with its own name. A value
crosses to its Python twin with a memo, so a `list` that holds itself crosses
as a Python list that holds itself.

## 3. `import reprlib`

`no_import`'s table of mirrored modules gains `reprlib`, with its sentence.
