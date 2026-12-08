# Design

The decision, its alternatives and its consequences are ADR 127
(`doc/adr/0127-tomllib-is-an-injected-class-mirroring-the-tomllib-module.md`).
This file keeps what is specific to the change.

## 1. `Tomllib` is built like `Json`

`poop/types/tomllib_.py` holds a `@final` class `Tomllib(Object,
name="Tomllib")` with `__slots__ = ()`, a `__new__` that refuses,
`TOMLDecodeError` as a class attribute and its functions as `@staticmethod`s.
`poop/transformers/tomllib_.py` holds `NAMESPACE = {"Tomllib": Tomllib}`.

## 2. Values

The native table goes through `to_poop`, which already turns `dict`, `list`,
`str`, `int`, `float`, `bool` and, since ADR 101, `date`, `time` and
`datetime` into their POOP values.

## 3. Arguments

`loads` takes the `str` behind a `Str`. `load` takes a `File` whose `_binary`
is set and hands `tomllib` the native file object behind it. `parse_float`
goes through `a_block` and is wrapped so `tomllib` hands it a native `str`
and the block receives a `Str`.

## 4. Failures

`TOMLDecodeError` is `module_mirror(tomllib.TOMLDecodeError, "ValueError")`,
raised with the native `msg`, `doc` and `pos`, as `Json.JSONDecodeError` is.
A file closed before `load` reads it raises the `ValueError` mirror.

## 5. `import tomllib`

`no_import`'s table of mirrored modules gains `tomllib`, with its sentence.
