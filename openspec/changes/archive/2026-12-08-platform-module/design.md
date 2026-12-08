# Design

The decision, its alternatives and its consequences are ADR 269
(`doc/adr/0269-platform-is-an-injected-class-mirroring-the-platform-module.md`). This file keeps what is specific to the change.

## 1. `Platform` is built like `Colorsys`

`poop/types/platform_.py` holds a `@final` class `Platform(Object, name="Platform")`
with `__slots__ = ()`, a `__new__` that refuses, and the module's queries as
`@staticmethod`s. `poop/transformers/platform_.py` holds
`NAMESPACE = {"Platform": Platform}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments and answers

`platform`'s two flags are guarded by `Base64`'s `_flag`, so a wrong kind is
refused naming the message. A `str` answer is a `Str`; a tuple goes through
`to_poop`; `uname` builds a POOP named tuple `uname_result` of six fields;
`freedesktop_os_release` goes through `Path`'s `answer`, so an `OSError` is
raised as its mirror, and `to_poop` copies the cached dict.

## 3. Holding the class to the module

`platform` has no `__all__`. The test takes the module's public names, minus
the modules it imports and minus the names ADR 269 leaves out, and asserts
they are exactly `Platform`'s messages.

## 4. `import platform`

`no_import`'s table of mirrored modules gains `platform`, with its sentence.
