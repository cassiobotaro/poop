# Design

The decision, its alternatives and its consequences are ADR 129
(`doc/adr/0129-functools-is-an-injected-class-mirroring-the-functools-module.md`).
This file keeps what is specific to the change.

## 1. `Functools` is built like `Itertools`

`poop/types/functools_.py` holds a `@final` class `Functools(Object,
name="Functools")` with `__slots__ = ()`, a `__new__` that refuses, its
functions as `@staticmethod`s, and `partial` and `Placeholder` as attributes.
`poop/transformers/functools_.py` holds `NAMESPACE = {"Functools":
Functools}`, added to `_BINDING_SOURCES`.

## 2. Native `functools` behind POOP classes

`partial`, `cache`, `lru_cache` and `singledispatch` keep the native object
CPython builds from the block and answer through it, so caching and dispatch
are CPython's. Each is wrapped in a POOP class (`partial`,
`lru_cache_wrapper`, `singledispatch`) that a program can print and send
messages to; the cache and dispatcher classes refuse to be built directly.

## 3. `Placeholder`

`PlaceholderType` is a POOP singleton printing `Placeholder`. `partial`
swaps it for `functools.Placeholder` on the way in and back on the way out
(`args`).

## 4. `cmp_to_key`

Answers a block that wraps an element in a POOP `KeyWrapper`, whose ordering
operators call the comparison block and compare its `int` answer with 0.

## 5. `singledispatch` and the bare builtin names

`register` and `dispatch` read their class through `unalias`, so `int`
registers the `Int` wrapper, as `is_instance` reads it (ADR 51).

## 6. `import functools`

`no_import`'s table of mirrored modules gains `functools`, with its sentence.
