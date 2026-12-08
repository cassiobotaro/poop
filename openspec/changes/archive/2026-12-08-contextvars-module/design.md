# Design

The decision, its alternatives and its consequences are ADR 271
(`doc/adr/0271-contextvars-is-an-injected-class-mirroring-the-contextvars-module.md`).
This file keeps what is specific to the change.

## 1. `Contextvars` is built like `Math`

`poop/types/contextvars_.py` holds a `@final` class
`Contextvars(Object, name="Contextvars")` with `__slots__ = ()`, a `__new__`
that refuses, `ContextVar`, `Token` and `Context` as attributes, and
`copy_context` as a `@staticmethod`. `poop/transformers/contextvars_.py`
holds `NAMESPACE = {"Contextvars": Contextvars}`, added to
`_BINDING_SOURCES`, which also reserves the name against shadowing.

## 2. The types wrap the native objects

`ContextVar`, `Token` and `Context` each hold the native object, so values
live in Python's own contexts and `asyncio` copies them into each task as it
does for any program. Values are stored as the POOP values the program hands.

A module table maps each native variable the program built to its POOP
`ContextVar`, so a `Context` answers its keys as the variables the program
holds, and leaves out the native variables of `decimal` and `asyncio`.

## 3. Refusals

A wrong kind is refused as a `TypeError` naming the message. CPython's
`LookupError`, `RuntimeError` and `ValueError` sentences name variables and
tokens by a `repr` with an address; each is reworded with the variable's
POOP form, `<ContextVar name='user'>`.

## 4. `import contextvars`

`no_import`'s table of mirrored modules gains `contextvars`, with its
sentence.
