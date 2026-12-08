# Design

The decision, its alternatives and its consequences are ADR 240
(`doc/adr/0240-shelve-is-an-injected-class-mirroring-part-of-the-shelve-module.md`). This file keeps what is specific to the change.

## 1. `Shelve` is built like `Math`

`poop/types/shelve_.py` holds a `@final` class `Shelve(Object, name="Shelve")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's functions as
`@staticmethod`s. `poop/transformers/shelve_.py` holds
`NAMESPACE = {"Shelve": Shelve}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments and answers

Each argument is guarded through the helpers in `poop/types/_argument.py`, so
a wrong kind is refused naming the message, and each answer comes back as a
POOP value. A failure the module raises keeps its own sentence when it names
no construct POOP forbids (ADR 38); only its class becomes the mirror
`except_` catches.

## 2a. Pickle's restriction

`Shelve.open` calls `shelve.open` with `serializer` and `deserializer` set to
`Pickle`'s restricted writer and reader, so what a shelf reads back is
already a POOP value, and with `writeback` the cache holds the program's own
values. A database failure is raised as `Dbm.error`, through `Dbm`'s handler.

## 3. `import shelve`

`no_import`'s table of mirrored modules gains `shelve`, with its sentence.
