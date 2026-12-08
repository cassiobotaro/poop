# Design

The decision, its alternatives and its consequences are ADR 151
(`doc/adr/0151-shlex-is-an-injected-class-mirroring-the-shlex-module.md`).
This file keeps what is specific to the change.

## 1. `Shlex` is built like `Textwrap`

`poop/types/shlex_.py` holds a `@final` class `Shlex(Object, name="Shlex")`
with `__slots__ = ()`, a `__new__` that refuses, and its three functions as
`@staticmethod`s. `poop/transformers/shlex_.py` holds
`NAMESPACE = {"Shlex": Shlex}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Arguments

A text is read through `text_wrapper.a_str` (`#split expects a str, got a
NoneType`). `comments` and `posix` must be a `bool` or a `Boolean`. `join`
walks any collection through `a_collection` and refuses an element that is
not a `str` as `#join's split_command must hold strs, got an int`, where
CPython's sentence comes from the regular expression `quote` runs.

## 3. Answers and refusals

`split` answers a `List` of `Str`s. `shlex`'s `ValueError`s (`No closing
quotation`, `No escaped character`) name the fault in the text and pass
through as the `ValueError` mirror (ADR 38).

## 4. `import shlex`

`no_import`'s table of mirrored modules gains `shlex` and its sentence.
