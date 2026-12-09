# Design

The decision, its alternatives and its consequences are ADR 283
(`doc/adr/0283-linecache-is-an-injected-class-mirroring-the-linecache-module.md`). This file keeps what is specific to the change.

## 1. `Linecache` is built like `Keyword`

`poop/types/linecache_.py` holds a `@final` class `Linecache(Object,
name="Linecache")` with `__slots__ = ()`, a `__new__` that refuses, and the
three functions as `@staticmethod`s over Python's own cache.

## 2. Arguments and answers

A file name is guarded by `Path`'s `a_segment` and turned into a `str` with
`os.fspath`, since `linecache` reads the name as a string. `lineno` is guarded
by `an_int`. `getline` answers a `Str`; the other two answer none.
