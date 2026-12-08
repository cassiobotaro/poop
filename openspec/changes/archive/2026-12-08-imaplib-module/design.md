# Design

The decision, its alternatives and its consequences are ADR 253
(`doc/adr/0253-imaplib-is-an-injected-class-mirroring-the-imaplib-module.md`). This file keeps what is specific to the change.

## 1. `Imaplib` is built like `Http.client`

`poop/types/imaplib_.py` holds a `@final` class `Imaplib(Object, name="Imaplib")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's classes and
constants as attributes. `poop/transformers/imaplib_.py` holds
`NAMESPACE = {"Imaplib": Imaplib}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments, answers and failures

Each argument is guarded through the helpers in `poop/types/_network.py`, so
a wrong kind is refused naming the message, and each answer comes back as a
POOP value. `_network.answer` raises the module's own exceptions as their
mirrors, copied with their fields, and every other failure as
`Urllib.request` raises it.

The commands that send strings and answer `(typ, data)` are built from one
table, `_COMMANDS`, into the class body: a POOP builtin's messages cannot be
added after the class is built. Each argument is checked to be a `str`, a
`bytes`, an `int`, a `bool` or none.

## 3. `import imaplib`

`no_import`'s table of mirrored modules gains `imaplib`, with its sentence.
