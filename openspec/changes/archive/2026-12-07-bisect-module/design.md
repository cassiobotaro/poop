# Design

The decision, its alternatives and its consequences are ADR 107
(`doc/adr/0107-bisect-is-an-injected-class-mirroring-the-bisect-module.md`).
This file keeps what is specific to the change.

## 1. `Bisect` is built like `Math`

`poop/types/bisect_.py` holds a `@final` class `Bisect(Object, name="Bisect")`
with `__slots__ = ()`, a `__new__` that refuses, and its functions as
`@staticmethod`s. `bisect` and `insort` are messages of their own that call
`bisect_right` and `insort_right`, so each refusal names the message the
program sent. `poop/transformers/bisect_.py` holds `NAMESPACE = {"Bisect":
Bisect}`, added to `_BINDING_SOURCES`, which also reserves the name against
shadowing.

## 2. The sequence is the collection's own storage

A POOP `List` keeps its elements in a native `list` and a `Tuple` in a native
`tuple` (`_items`). The functions hand that storage to `bisect`, so the search
runs in CPython's C implementation, and `insort` inserts into the program's
own `list`. The `bisect` functions take a `list` or a `tuple`; the `insort`
functions take a `list` only. Anything else is refused before `bisect` sees
it, where CPython would answer `object of type 'set' has no len()`, a builtin
POOP bans.

## 3. Arguments

`lo` goes through `an_int`, `hi` through `an_int` with `None` as absent, and
`key` through `a_key` when present. A negative `lo` raises `bisect`'s own
sentence, `lo cannot be negative`, as the `ValueError` mirror. Elements are
compared with `<`, so elements that do not order are refused as `list.sort`
refuses them.

## 4. `import bisect`

`no_import`'s table of mirrored modules gains `bisect`, with its sentence.
