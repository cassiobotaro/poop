# Design

The decision, its alternatives and its consequences are ADR 266
(`doc/adr/0266-mailbox-is-an-injected-class-mirroring-the-mailbox-module.md`). This file keeps what is specific to the change.

## 1. `Mailbox` is built like `Math`

`poop/types/mailbox_.py` holds a `@final` class `Mailbox(Object, name="Mailbox")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's types and
exceptions as class attributes. `poop/transformers/mailbox_.py` holds
`NAMESPACE = {"Mailbox": Mailbox}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Mailboxes and messages

Each format is a POOP type over the native mailbox, sharing a base,
`BaseMailbox` (named `Mailbox`, as Python's is), that answers `Dict`'s
spelling and is a collection of its messages. The base knows the kind of its
keys, `int` or, for `Maildir`, `str`, and refuses any other naming the message.
A native `KeyError` becomes `no_key`'s sentence.

Each message type subclasses `Email`'s `Message` and sets `_NATIVE` to its
Python class, so it answers every header and payload message `Email` does
without a change to `poop/types/email_.py`. A native message `mailbox` answers
is wrapped as the POOP type of its class, most derived first.

## 3. Failures

`mailbox`'s exceptions are mirrors; an `OSError` is raised through `Path`'s
handler, and a `ValueError` (`subdir must be 'new' or 'cur'`) as its mirror.

## 4. `import mailbox`

`no_import`'s table of mirrored modules gains `mailbox`, with its sentence.
