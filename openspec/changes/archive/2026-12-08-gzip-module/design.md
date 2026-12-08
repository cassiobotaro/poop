# Design

The decision, its alternatives and its consequences are ADR 126
(`doc/adr/0126-gzip-is-an-injected-class-mirroring-the-gzip-module.md`).
This file keeps what is specific to the change.

## 1. `Gzip` is built like `Zlib`

`poop/types/gzip_.py` holds a `@final` class `Gzip(Object, name="Gzip")` with
`__slots__ = ()`, a `__new__` that refuses, `BadGzipFile` as a class
attribute and its functions as `@staticmethod`s. `poop/transformers/gzip_.py`
holds `NAMESPACE = {"Gzip": Gzip}`, added to `_BINDING_SOURCES`.

## 2. `open` answers a `File`

`Gzip.open` hands `gzip.open` the native target: the `str` behind a `Str`,
the native path behind a `Path`, or the native file object behind a `File`.
It wraps the answer with `File._of(native, binary="t" not in mode)`, so a
`GzipFile` and its text wrapper are read and written through the messages
`File` already has. Errors raised later, while the `File` is read, are
mapped by `File`'s own `answer` and by `NATIVE_TO_POOP`.

## 3. Failures

`BadGzipFile` is `module_mirror(gzip.BadGzipFile, "OSError")`. Every native
call goes through `answer`, which uses `Path`'s `answer` for `OSError` and
`ValueError` and raises `zlib.error` as `Zlib.error` and `EOFError` as its
mirror, each with the native sentence.

## 4. `import gzip`

`no_import`'s table of mirrored modules gains `gzip`, with its sentence.
