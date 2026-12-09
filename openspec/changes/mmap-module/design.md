# Design

The decision, its alternatives and its consequences are ADR 287
(`doc/adr/0287-mmap-maps-a-file-opened-as-bytes.md`). This file keeps what is specific to the change.

## 1. `Mmap` is built like `Cmd`

`poop/types/mmap_.py` holds a `@final` class `Mmap(Object, name="Mmap")` with
`__slots__ = ()`, a `__new__` that refuses, and `mmap`, the constants as
`Int`s and `error` as the `OSError` mirror, as class attributes.

## 2. The map

A `@final` POOP type `mmap` holds the native map in `_raw`. Its constructor
reads the descriptor from a binary `File` (`_descriptor`) and builds the map
through `Path`'s `answer`, which raises the native `OSError` and `ValueError`
as their mirrors. Every message guards its arguments with `an_int` or
`bytes_like` and calls the native method through the same `answer`. `at` and
`at_put` word an index out of range as `List` does (`_at.py`); `slice`
resolves its arguments as `Bytes.slice` does.
