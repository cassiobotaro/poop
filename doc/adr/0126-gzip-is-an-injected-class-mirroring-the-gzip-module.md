# 126. Gzip is an injected class mirroring the gzip module

Date: 2026-12-08

## Status

Accepted

## Context

ADR 125 made `Zlib` an injected class mirroring Python's `zlib` module, and ADR 111 gave POOP file I/O through `Path`, whose `open` answers a `File`. A POOP program that reads a `.gz` log or writes a compressed export still has no way to do it, and `import gzip` is refused (ADR 9).

The project owner asked for `gzip` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `bytes` and file objects have no gzip method, so the functions live on `Gzip` alone.

`gzip.__all__` holds `compress`, `decompress`, `open`, `BadGzipFile` and `GzipFile`. `gzip.open` answers a `GzipFile` in binary mode and a text wrapper around one in text mode. Both are file objects with the methods a `File` already answers.

## Decision

`Gzip` is injected into every program beside the other injected classes. It has no instances.

- `compress(data, compresslevel=6, *, mtime=0)` and `decompress(data)` are messages with `gzip`'s parameters. Data is a `bytes`, a `bytearray` or a `memoryview`, and the answer is `bytes`.
- `open(filename, mode="rb", compresslevel=6, encoding, errors, newline)` answers a `File`, the type `Path.open` answers: it reads and writes `bytes` in binary mode and `str` in text mode, walks its lines with every collection message, and is a context manager for `With`. `filename` is a `str`, a `Path`, or an open binary `File`, which `gzip` reads or writes through, as Python's takes a file object.
- `BadGzipFile` is an attribute: the mirror of `gzip.BadGzipFile`, under the `OSError` mirror, as in Python.
- `GzipFile` has no POOP form. `open` answers its instances as a `File`, and a second spelling of the same object would add a class whose `mtime`, `peek` and `rewind` no other `File` has.

A failure keeps `gzip`'s exception and sentence, as ADR 38 asks: `BadGzipFile: Not a gzipped file (b'he')`, `EOFError: Compressed file ended before the end-of-stream marker was reached`, a corrupt deflate stream as `Zlib.error`, and a failure on the disk as `Path`'s are (`FileNotFoundError: No such file or directory: 'x.gz'`). A wrong kind is refused in POOP's words: `#compress expects bytes, got a str`, `#open expects a str, a path or a file, got an int`.

## Consequences

- `import gzip` is answered with `import is forbidden — gzip is already in scope as Gzip, as in Gzip.compress(b"data")`. The general sentence lists `Gzip` among the injected names.
- A program's own class named `Gzip` is refused as a shadow of an injected name.
- A compressed file is read and written as any other `File`; nothing about `File` changes.
- `tests/test_types/test_gzip.py` holds `Gzip` to `gzip.__all__` without `GzipFile`: a name a later Python adds fails it until `Gzip` answers it.
