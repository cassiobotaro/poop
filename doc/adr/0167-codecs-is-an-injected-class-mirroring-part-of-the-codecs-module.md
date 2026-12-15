# 167. Codecs is an injected class mirroring part of the codecs module

Date: 2026-12-08

## Status

Accepted

Amended by [214. Text is coded in every encoding Python has](0214-text-is-coded-in-every-encoding-python-has.md)

Amended by [215. A program registers its own codec](0215-a-program-registers-its-own-codec.md)

Amended by [216. A program adds and reads error handlers](0216-a-program-adds-and-reads-error-handlers.md)

## Context

A POOP program that decodes bytes arriving in pieces, such as a stream read a block at a time, splits a character between two pieces and fails on both, and one that strips a byte-order mark spells the mark's bytes by hand. `import codecs` is refused (ADR 9).

ADR 46 limits every text encoding a program names to `utf-8`, `utf-16`, `latin-1` and `ascii`, and every error handler to `strict`, `ignore` and `replace`. `codecs.__all__` reaches past both: `register` adds encodings, `register_error` adds handlers, and `lookup` answers any codec Python knows, `rot13` and `base64` among them. Its other names are `encode` and `decode`; the incremental codecs and `iterencode` and `iterdecode`; the stream classes and `getreader` and `getwriter`; `open` and `EncodedFile`, which open or recode a file; the base classes a Python codec extends; the byte-order marks; and six `*_errors` functions and `lookup_error`, which take a `UnicodeError`.

The project owner chose to mirror `codecs` within ADR 46's four encodings, over opening every encoding or leaving the module out.

## Decision

`Codecs` is injected into every program beside the other injected classes. It has no instances. Every encoding and handler it takes passes `poop/types/_codec.py`, the one place ADR 46 names, so it accepts and refuses what `str.encode` does.

- `encode(obj, encoding, errors)` takes a `str` and answers a `bytes`; `decode(obj, encoding, errors)` takes bytes and answers a `str`. `utf-8` is the default encoding, as in Python.
- `lookup(encoding)` answers a `CodecInfo` with `name`, Python's canonical name for the encoding, and `encode` and `decode`, which answer a `(result, length consumed)` tuple. `getencoder` and `getdecoder` answer those two as blocks.
- `getincrementalencoder(encoding)` and `getincrementaldecoder(encoding)` answer a block over `errors` that builds an `IncrementalEncoder` or an `IncrementalDecoder`. They answer `encode(input, final)` or `decode(input, final)` and `reset`, and the encoder also `getstate` and `setstate`. A decoder holds a character split between two pieces until the next one completes it.
- `iterencode` and `iterdecode` take a collection and answer a `list` of the non-empty pieces.
- The byte-order marks are `bytes` attributes.

Left out:

- `register` and `register_error`, which add encodings and handlers past ADR 46's.
- `open`, deprecated since Python 3.14, and `EncodedFile`. `Path.open(encoding=...)` and `Io.TextIOWrapper` (ADR 159) open and wrap a file with an encoding.
- `CodecInfo`'s constructor, `Codec`, `IncrementalEncoder`, `IncrementalDecoder`, `StreamReader`, `StreamWriter`, `StreamReaderWriter` and `StreamRecoder` as classes a program builds or extends, and `getreader` and `getwriter`, which answer the stream classes.
- `strict_errors`, `ignore_errors`, `replace_errors`, `xmlcharrefreplace_errors`, `backslashreplace_errors`, `namereplace_errors` and `lookup_error`, which take or answer a function over a `UnicodeError`; POOP does not mirror the `Unicode*` classes (ADR 46).

A wrong kind is refused in POOP's words, naming the message, as ADR 38 asks: `Codecs.encode(5)` answers `#encode expects a str, got an int`. An unknown encoding or handler, and text an encoding cannot carry, are refused in ADR 46's words: `unknown encoding 'rot13' — POOP encodes utf-8, utf-16, latin-1 and ascii`, `ascii cannot encode 'é' at position 0`.

## Consequences

- `import codecs` is answered with `import is forbidden — codecs is already in scope as Codecs, as in Codecs.encode("olá", "utf-8")`. The general sentence lists `Codecs` among the injected names.
- A program's own class named `Codecs` is refused as a shadow of an injected name.
- ADR 46 still holds: no message, `Codecs`'s included, takes a fifth encoding.
- `tests/test_types/test_codecs.py` holds `Codecs` to `codecs.__all__` less the twenty-one names left out: a name a later Python adds fails it until `Codecs` answers it.
