# Design

The decision, its alternatives and its consequences are ADR 268
(`doc/adr/0268-errno-is-an-injected-class-mirroring-the-errno-module.md`). This file keeps what is specific to the change.

## 1. `Errno` is built like `Math`

`poop/types/errno_.py` holds a `@final` class `Errno(Object, name="Errno")`
with `__slots__ = ()` and a `__new__` that refuses. `poop/transformers/errno_.py`
holds `NAMESPACE = {"Errno": Errno}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. The codes are the host's

The class body fills its own namespace with one `Int` per name of `dir(errno)`
that starts with `E`, so no code is spelled out and none is missing on another
system. `errorcode` is `to_poop(dict(errno.errorcode))`, a `Dict`.

## 3. `import errno`

`no_import`'s table of mirrored modules gains `errno`, with its sentence.
