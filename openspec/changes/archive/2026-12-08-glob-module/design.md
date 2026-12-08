# Design

The decision, its alternatives and its consequences are ADR 132
(`doc/adr/0132-glob-is-an-injected-class-mirroring-the-glob-module.md`).
This file keeps what is specific to the change.

## 1. `Glob` is built like `Math`

`poop/types/glob_.py` holds a `@final` class `Glob(Object, name="Glob")` with
`__slots__ = ()`, a `__new__` that refuses, and its functions as
`@staticmethod`s. `poop/transformers/glob_.py` holds `NAMESPACE = {"Glob":
Glob}`, added to `_BINDING_SOURCES` after `Path`, which also reserves the name
against shadowing.

## 2. Arguments

The pattern is the raw `str` or `bytes` behind a POOP `Str` or `Bytes`.
`root_dir` is absent, that raw text, or the native path behind a POOP path.
`recursive` and `include_hidden` go through `_unwrap_bool`. `translate`
takes a `str` pattern only, and `seps` as a `str` or a collection of `str`.

## 3. Answers

`glob` answers a POOP `list` of the names as POOP values; `iglob` wraps the
native generator in `GlobIterator`, an `_IteratorBase` named
`glob_iterator`, so it answers `next`, `has_next` and every collection
message. `escape` answers a `Str` or a `Bytes`; `translate` a `Str`.

## 4. Failures

The native call goes through `Path`'s `answer`, so a failure on the disk is
worded as `Path` words it. A `TypeError` `glob` raises itself (a `str`
pattern under a `bytes` `root_dir`) is raised as the mirror with its own
sentence.

## 5. `import glob`

`no_import`'s table of mirrored modules gains `glob`, with its sentence.
