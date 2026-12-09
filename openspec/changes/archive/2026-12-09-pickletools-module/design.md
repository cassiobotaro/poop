# Design

The decision, its alternatives and its consequences are ADR 282
(`doc/adr/0282-pickletools-is-an-injected-class-mirroring-the-pickletools-module.md`). This file keeps what is specific to the change.

## 1. `Pickletools` is built like `Keyword`

`poop/types/pickletools_.py` holds a `@final` class `Pickletools(Object,
name="Pickletools")` with `__slots__ = ()`, a `__new__` that refuses, and the
module's three functions as `@staticmethod`s. `poop/transformers/pickletools_.py`
holds the namespace, added to `_BINDING_SOURCES`.

## 2. Arguments and answers

The pickle is guarded by `bytes_like`, `out` by the text-file guard `Cmd` and
`Traceback` use, the two counts by `an_int`. `_read` turns the `ValueError`
`pickletools` raises for a broken pickle into its mirror, keeping the sentence.
`genops` drains Python's generator into a `List` of `Tuple`s, converting each
argument with `to_poop`.
