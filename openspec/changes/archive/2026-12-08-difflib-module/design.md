# Design

The decision, its alternatives and its consequences are ADR 123
(`doc/adr/0123-difflib-is-an-injected-class-mirroring-the-difflib-module.md`).
This file keeps what is specific to the change.

## 1. `Difflib` is built like `Textwrap`

`poop/types/difflib_.py` holds a `@final` class `Difflib` with `__slots__ =
()`, a `__new__` that refuses, its functions as `@staticmethod`s and its four
classes as class attributes. `poop/transformers/difflib_.py` holds its
`NAMESPACE`.

## 2. Arguments

Lines are a POOP `list` or `tuple` of `str` (of `bytes` for `diff_bytes`). A
`SequenceMatcher` compares a `str` character by character, or a `list` or
`tuple` element by element through the POOP elements' own `==` and hash. A
junk filter is a block, wrapped so `difflib` calls it with a POOP value and
reads its answer's truth. An omitted filter is `difflib`'s default
(`IS_CHARACTER_JUNK` for `ndiff`'s and `HtmlDiff`'s `charjunk`); `None`
written out is no filter. `diff_bytes`'s `dfunc` is `Difflib.unified_diff` or
`Difflib.context_diff`, mapped to `difflib`'s own function; `IS_LINE_JUNK`'s
`pat` is a compiled `str` `Pattern`.

## 3. Answers

Generators become one-shot iterators named after the message: `ndiff`,
`restore`, `unified_diff`, `context_diff`, `diff_bytes`, `compare` and
`get_grouped_opcodes`. `restore` is walked at once, so a bad `which` is
refused when the message is sent. `Match` is a `Tuple` subclass, as
`Statistics.LinearRegression` is, with `a`, `b` and `size` as properties and
Python's `repr`. Opcodes are `tuple`s of a `str` and four `int`s.

## 4. `SequenceMatcher`'s attributes

They are read-only properties over the native matcher, and `a`, `b` and
`isjunk` answer the POOP values the program gave. `set_seq2` re-wraps the
junk filter, since whether `b`'s elements reach it as POOP values depends on
`b`'s kind.

## 5. `import difflib`

`no_import`'s table of mirrored modules gains `difflib`.
