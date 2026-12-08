# 125. Zlib is an injected class mirroring the zlib module

Date: 2026-12-08

## Status

Accepted

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. A POOP program that packs data, checks a CRC, or reads a stream another program compressed has no way to do it, and `import zlib` is refused (ADR 9).

The project owner asked for `zlib` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `bytes` has no `compress`, so the functions cannot be messages of `bytes`.

`zlib.compressobj` and `zlib.decompressobj` answer objects of `zlib`'s own classes, `Compress` and `Decompress`, which the module does not export under any name. `zlib.error` derives from `Exception` alone.

## Decision

`Zlib` is injected into every program beside the other injected classes. It has no instances.

Every public name of Python 3.15's `zlib` is reachable on the class under its own name:

- The constants (`MAX_WBITS`, `DEFLATED`, `Z_BEST_COMPRESSION`, every `Z_*` flush mode and strategy, `DEF_BUF_SIZE`, `DEF_MEM_LEVEL`, `ZLIB_VERSION`, `ZLIB_RUNTIME_VERSION`) are attributes: an `int`, or a `str` for the two versions.
- `compress`, `decompress`, `crc32`, `adler32`, `crc32_combine` and `adler32_combine` are messages with `zlib`'s parameters, positional-only where `zlib`'s are. Data is a `bytes`, a `bytearray` or a `memoryview`; the answers are `bytes` or an `int`.
- `compressobj` and `decompressobj` answer a `Compress` and a `Decompress`, POOP types named after `zlib`'s classes. They answer `compress`/`decompress`, `flush` and `copy`. `Decompress`'s `eof`, `unused_data` and `unconsumed_tail` are read-only attributes, as they are in Python. Neither class can be built directly: `Compress()` names `Zlib.compressobj()`.
- `error` is an attribute: the mirror of `zlib.error`, built under the `Exception` mirror, as `Statistics.StatisticsError` is built under `ValueError`'s. `except_(Zlib.error, …)` catches what `except zlib.error` catches. It is reported under its Python name, `error`.

Refusals follow ADR 38 and ADR 94: a wrong kind in POOP's words (`#compress expects bytes, got a str`, `#compress's level must be an int, got a str`), a wrong value in `zlib`'s own sentence raised as the mirror (`Zlib.error`, `ValueError` or `OverflowError`).

## Consequences

- `import zlib` is answered with `import is forbidden — zlib is already in scope as Zlib, as in Zlib.compress(b"data")`. The general sentence lists `Zlib` among the injected names.
- A program's own class named `Zlib` is refused as a shadow of an injected name.
- A failure reads `error: Error -3 while decompressing data: incorrect header check`, without CPython's `zlib.` prefix, since POOP reports every mirror under its bare name.
- `zlib` has no `__all__`, so `tests/test_types/test_zlib.py` holds `Zlib` to the module's public names: a name a later Python adds fails it until `Zlib` answers it.
