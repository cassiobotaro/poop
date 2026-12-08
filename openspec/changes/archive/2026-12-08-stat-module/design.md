# Design

The decision, its alternatives and its consequences are ADR 267
(`doc/adr/0267-stat-is-an-injected-class-mirroring-the-stat-module.md`). This file keeps what is specific to the change.

## 1. `Stat` is built like `Math`

`poop/types/stat_.py` holds a `@final` class `Stat(Object, name="Stat")`
with `__slots__ = ()`, a `__new__` that refuses, the module's constants as
`Int` class attributes, as `Zlib` and `Locale` hold theirs, and its functions
as `@staticmethod`s. `poop/transformers/stat_.py` holds
`NAMESPACE = {"Stat": Stat}`, added to `_BINDING_SOURCES`, which also reserves
the name against shadowing.

## 2. Arguments and answers

`stat` has no `__all__`, so the test holds `Stat` to every public name of the
module, as `test_zlib.py` does for `zlib`. Every name is defined by the pure
`stat.py` on every platform, so the class body names each one.

Every function takes one `mode`, guarded by `an_int`. `_stat` reads it as a C
unsigned integer and answers `OverflowError` in C's words for a negative or a
too large mode; `Stat` answers `OverflowError` too, in POOP's words. Each
answer comes back as a POOP `int`, `bool` or `str`.

## 3. `import stat`

`no_import`'s table of mirrored modules gains `stat`, with its sentence.
