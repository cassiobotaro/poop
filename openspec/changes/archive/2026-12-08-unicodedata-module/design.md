# Design

The decision, its alternatives and its consequences are ADR 122
(`doc/adr/0122-unicodedata-is-an-injected-class-mirroring-the-unicodedata-module.md`).
This file keeps what is specific to the change.

## 1. `Unicodedata` is built like `Math`

`poop/types/unicodedata_.py` holds a `@final` class `Unicodedata` with
`__slots__ = ()`, a `__new__` that refuses, its functions as
`@staticmethod`s, and `UCD`, `unidata_version` and `ucd_3_2_0` as class
attributes. `poop/transformers/unicodedata_.py` holds its `NAMESPACE`.

## 2. `name`

Every POOP class answers `name()` through a `class_side` descriptor on
`PoopMeta`, a data descriptor that wins over a `staticmethod` of the same
name. `Unicodedata`'s metaclass, `_UnicodedataMeta(PoopMeta)`, redefines that
descriptor: no argument answers the class's name; a character, with an
optional default, is `unicodedata.name`.

## 3. One body for the module and `UCD`

The fourteen functions `UCD` shares with the module are module-level
functions taking the database, so `Unicodedata` passes the module and a `UCD`
passes its native. `UCD` and `Segment` refuse construction, as Python's do,
and are made by a private `_of`.

## 4. Arguments, defaults and answers

A character argument must be a `str` of length one, refused in POOP's words
otherwise. `decimal`, `digit`, `numeric` and `name` take an optional default:
absent, `unicodedata`'s `ValueError` is raised; given, it is answered
unchanged, `None` included. `lookup`'s `KeyError` and the `ValueError`s pass
through in `unicodedata`'s sentence, as mirrors.

## 5. `iter_graphemes`

It walks the native iterator lazily, wrapping each native segment in a
`Segment` whose `start` and `end` are read-only properties, whose `str` is
the cluster and whose `repr` is Python's `<Segment 0:2>`. The iterator is
named after CPython's class, `GraphemeBreakIterator`.

## 6. `import unicodedata`

`no_import`'s table of mirrored modules gains `unicodedata`.
