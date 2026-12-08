# Design

The decision, its alternatives and its consequences are ADR 265
(`doc/adr/0265-netrc-is-an-injected-class-mirroring-the-netrc-module.md`). This file keeps what is specific to the change.

## 1. `Netrc` is built like `Filecmp`

`poop/types/netrc_.py` holds a `@final` class `Netrc(Object, name="Netrc")`
with `__slots__ = ()`, a `__new__` that refuses, and `netrc` and
`NetrcParseError` as class attributes. `poop/transformers/netrc_.py` holds
`NAMESPACE = {"Netrc": Netrc}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. A `netrc` keeps POOP dicts

`netrc` parses the file with Python's `netrc.netrc` and keeps `hosts` and
`macros` as POOP `dict`s converted once. `authenticators` and `print` read
those `dict`s, so a program's change to them is seen, as it is in Python.
`print` hands them back to Python's `__repr__` so the format stays Python's.

## 3. `NetrcParseError`

A module mirror under `Exception`, with `msg`, `filename` and `lineno` read
from the native's fields and `netrc`'s own `__str__`. A parse failure is
copied into it with its fields; an `OSError` goes through `Path`'s `answer`.

## 4. `import netrc`

`no_import`'s table of mirrored modules gains `netrc`, with its sentence.
