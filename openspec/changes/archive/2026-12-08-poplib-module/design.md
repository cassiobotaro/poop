# Design

The decision, its alternatives and its consequences are ADR 251
(`doc/adr/0251-poplib-is-an-injected-class-mirroring-the-poplib-module.md`). This file keeps what is specific to the change.

## 1. `Poplib` is built like `Http.client`

`poop/types/poplib_.py` holds a `@final` class `Poplib(Object, name="Poplib")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's classes and
constants as attributes. `poop/transformers/poplib_.py` holds
`NAMESPACE = {"Poplib": Poplib}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments, answers and failures

Each argument is guarded through the helpers in `poop/types/_network.py`, so
a wrong kind is refused naming the message, and each answer comes back as a
POOP value. `_network.answer` raises the module's own exceptions as their
mirrors, copied with their fields, and every other failure as
`Urllib.request` raises it.

`POP3_SSL` and `stls` refuse any `context` but none through
`_network.no_context`, and Python's default context verifies the server.

## 3. `import poplib`

`no_import`'s table of mirrored modules gains `poplib`, with its sentence.
