# Design

The decision, its alternatives and its consequences are ADR 254
(`doc/adr/0254-ftplib-is-an-injected-class-mirroring-the-ftplib-module.md`). This file keeps what is specific to the change.

## 1. `Ftplib` is built like `Http.client`

`poop/types/ftplib_.py` holds a `@final` class `Ftplib(Object, name="Ftplib")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's classes and
constants as attributes. `poop/transformers/ftplib_.py` holds
`NAMESPACE = {"Ftplib": Ftplib}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments, answers and failures

Each argument is guarded through the helpers in `poop/types/_network.py`, so
a wrong kind is refused naming the message, and each answer comes back as a
POOP value. `_network.answer` raises the module's own exceptions as their
mirrors, copied with their fields, and every other failure as
`Urllib.request` raises it.

A callback is wrapped so the program's block is sent POOP values, and a
file to store is unwrapped from a binary `File`. `all_errors` is a POOP
`Tuple` of the mirrors, which `Try.except_` already unwraps.

## 3. `import ftplib`

`no_import`'s table of mirrored modules gains `ftplib`, with its sentence.
