# Design

The decision, its alternatives and its consequences are ADR 252
(`doc/adr/0252-smtplib-is-an-injected-class-mirroring-the-smtplib-module.md`). This file keeps what is specific to the change.

## 1. `Smtplib` is built like `Http.client`

`poop/types/smtplib_.py` holds a `@final` class `Smtplib(Object, name="Smtplib")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's classes and
constants as attributes. `poop/transformers/smtplib_.py` holds
`NAMESPACE = {"Smtplib": Smtplib}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments, answers and failures

Each argument is guarded through the helpers in `poop/types/_network.py`, so
a wrong kind is refused naming the message, and each answer comes back as a
POOP value. `_network.answer` raises the module's own exceptions as their
mirrors, copied with their fields, and every other failure as
`Urllib.request` raises it.

`send_message` unwraps the `Message` `Email` built. `auth` hands Python a
function that sends the program's block the challenge as a `bytes`, or no
argument at first, and hands back what the block answered as a native value.
`SMTPException` descends from `OSError`, so `_network.answer` looks the
module's classes up before the builtin mirrors.

## 3. `import smtplib`

`no_import`'s table of mirrored modules gains `smtplib`, with its sentence.
