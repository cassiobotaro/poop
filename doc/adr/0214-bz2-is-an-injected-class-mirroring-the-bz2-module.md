# 214. Bz2 is an injected class mirroring the bz2 module

Date: 2026-12-08

## Status

Accepted

## Context

ADR 125 mirrored `zlib` and ADR 126 `gzip`, whose `open` answers the `File` that `Path.open` answers (ADR 111), so a compressed file is read and written as any other. A POOP program that reads or writes a `.bz2` file, the format many archives and data dumps ship in, has no spelling for it, and `import bz2` is refused (ADR 9).

The project owner asked for `bz2` under the rules set for `Math` (ADR 94): the module is a class, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. `bytes` has no `compress`.

`bz2.__all__` holds `compress`, `decompress`, `open`, the class `BZ2File` that `open` answers, and the streaming classes `BZ2Compressor` and `BZ2Decompressor`.

## Decision

`Bz2` is injected into every program beside the other injected classes. It has no instances.

- `compress`, `decompress` and `open` are messages of the class with `bz2`'s parameters. `compress` and `decompress` take a `bytes`, a `bytearray` or a `memoryview` and answer a `bytes`.
- `open` takes a `str`, a `Path` or a `File` already open, and answers a `File`, binary unless its mode holds `t`, as `Gzip.open` does. `BZ2File` is left out as a name: what `open` answers is a `File`, and a program has no other use for the class.
- `BZ2Compressor` and `BZ2Decompressor` are POOP types, reached as attributes of the class and built by calling them: `Bz2.BZ2Compressor(9)`. They answer Python's messages, and `eof`, `unused_data` and `needs_input` are attributes, as in Python (ADR 115).
- The disk is reached with no sandbox, as `Path` reaches it (ADR 111).

A wrong kind is refused in POOP's words, naming the message (`#compress expects bytes, got a str`), as ADR 38 asks. `bz2`'s own sentences name the stream, `Invalid data stream`, `End of stream already reached`, `compresslevel must be between 1 and 9`, and pass through as the `OSError`, `EOFError` and `ValueError` mirrors `except_` catches. A failure on the disk is worded as `Path`'s are.

## Consequences

- `import bz2` is answered with `import is forbidden — bz2 is already in scope as Bz2, as in Bz2.compress(b"data")`. The general sentence lists `Bz2` among the injected names.
- A program's own class named `Bz2` is refused as a shadow of an injected name.
- `tests/test_types/test_bz2.py` holds `Bz2` to `bz2.__all__` less `BZ2File`: a name a later Python adds fails it until `Bz2` answers it.
