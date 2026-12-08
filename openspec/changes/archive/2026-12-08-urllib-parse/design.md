# Design

The decision, its alternatives and its consequences are ADR 171
(`doc/adr/0171-urllib-is-an-injected-class-and-urllib-parse-its-attribute.md`).
This file keeps what is specific to the change.

## 1. Two classes

`poop/types/urllib_.py` holds `Parse(Object, name="Urllib.parse")` with the
functions as `@staticmethod`s and the result classes as class attributes, and
`Urllib(Object, name="Urllib")` with `parse = Parse`. Both are `@final` and
refuse to be instantiated. `poop/transformers/urllib_.py` holds
`NAMESPACE = {"Urllib": Urllib}`.

## 2. Results

Each result class is built from `namedtuple` (ADR 114) with the fields of
CPython's, and a mixin that rebuilds the native result to answer `geturl`,
`username`, `password`, `hostname` and `port`. `geturl`, `encode` and `decode`
are made per class so a wrong call names the result's class. A native result
is mapped to its POOP class by type.

## 3. Arguments and refusals

A URL or a part of one is the raw `str` or `bytes` behind a POOP value, or a
`TypeError` in POOP's words. `urlencode`'s `query` and the components of
`urlunparse` and `urlunsplit` go through `to_python`. A `TypeError` or
`ValueError` `urllib.parse` raises is raised as the mirror with its own
sentence. `quote_via` is wrapped so the block sees POOP values and its answer
goes back native.
