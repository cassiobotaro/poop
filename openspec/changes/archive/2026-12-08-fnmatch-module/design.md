# Design

The decision, its alternatives and its consequences are ADR 131
(`doc/adr/0131-fnmatch-is-an-injected-class-mirroring-the-fnmatch-module.md`).
This file keeps what is specific to the change.

## 1. `Fnmatch` is built like `Math`

`poop/types/fnmatch_.py` holds a `@final` class `Fnmatch(Object,
name="Fnmatch")` with `__slots__ = ()`, a `__new__` that refuses, and its
functions as `@staticmethod`s. `poop/transformers/fnmatch_.py` holds
`NAMESPACE = {"Fnmatch": Fnmatch}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments

A name or a pattern is the raw `str` or `bytes` behind a POOP `Str` or
`Bytes`; anything else is refused before `fnmatch` sees it, where CPython
would answer `expected str, bytes or os.PathLike object, not int`, naming a
protocol POOP has no word for. `names` is walked as any collection is
(`a_collection`), and each element is held to the same rule. `translate`
takes a `str` only: its answer is a `re` pattern, and Python's refuses a
`bytes` with a sentence about decoding.

## 3. Answers

`fnmatch` and `fnmatchcase` answer `true` or `false`; `filter` and
`filterfalse` answer a POOP `list` of the names as POOP values; `translate`
answers a `Str`. A `TypeError` `fnmatch` raises itself (a `str` name against a
`bytes` pattern) is raised as the mirror with its own sentence.

## 4. `import fnmatch`

`no_import`'s table of mirrored modules gains `fnmatch`, with its sentence.
