# 215. Lzma is an injected class mirroring the lzma module

Date: 2026-12-08

## Status

Accepted

## Context

ADRs 126 and 214 mirrored `gzip` and `bz2`, whose `open` answers the `File` that `Path.open` answers (ADR 111). A POOP program that reads or writes a `.xz` file, the format most source archives ship in, has no spelling for it, and `import lzma` is refused (ADR 9).

The project owner asked for `lzma` under the rules set for `Math` (ADR 94). `lzma.__all__` holds twenty-eight constants (container formats, integrity checks, filter ids, match finders, modes and presets), `compress`, `decompress`, `open`, `is_check_supported`, the classes `LZMAFile`, `LZMACompressor` and `LZMADecompressor`, and the exception `LZMAError`. A custom filter chain is a list of dicts of ints.

## Decision

`Lzma` is injected into every program beside the other injected classes. It has no instances. It is built as `Bz2` is:

- The constants are `int` attributes. `compress`, `decompress`, `open` and `is_check_supported` are messages of the class with `lzma`'s parameters.
- `open` takes a `str`, a `Path` or a `File` already open, and answers a `File`; `LZMAFile` is left out as a name.
- `LZMACompressor` and `LZMADecompressor` are POOP types reached as attributes of the class, and `check`, `eof`, `unused_data` and `needs_input` are attributes, as in Python (ADR 115).
- A filter chain is a POOP `list` of `dict`s, each with `str` keys and `int` values, converted to the natives `lzma` reads. A chain of another shape is refused in POOP's words (`#compress's filters must hold dicts, got an int`), where CPython would answer inside its option parser.
- `LZMAError` is mirrored under `Exception`, reached as `Lzma.LZMAError`.
- The disk is reached with no sandbox, as `Path` reaches it (ADR 111).

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks. `lzma`'s own sentences, `Input format not supported by decoder`, `Invalid or unsupported options`, `Must specify filters for FORMAT_RAW`, pass through as the mirrors `except_` catches.

## Consequences

- `import lzma` is answered with `import is forbidden — lzma is already in scope as Lzma, as in Lzma.compress(b"data")`. The general sentence lists `Lzma` among the injected names.
- A program's own class named `Lzma` is refused as a shadow of an injected name.
- `tests/test_types/test_lzma.py` holds `Lzma` to `lzma.__all__` less `LZMAFile`: a name a later Python adds fails it until `Lzma` answers it.
