# 262. Zstd is an injected class mirroring the compression.zstd module

Date: 2026-12-08

## Status

Accepted

## Context

ADRs 214 and 215 mirrored `bz2` and `lzma`, whose `open` answers the `File` that `Path.open` answers (ADR 111). Python 3.14 added Zstandard to the standard library as `compression.zstd`, the first module of the new `compression` package. A POOP program that reads or writes a `.zst` file has no spelling for it, and `import compression.zstd` is refused (ADR 9).

The project owner asked for it in the batch that follows the network modules, under the rules set for `Math` (ADR 94). `compression.zstd.__all__` holds `COMPRESSION_LEVEL_DEFAULT`, `zstd_version` and `zstd_version_info`; `compress`, `decompress`, `open`, `train_dict`, `finalize_dict`, `get_frame_info` and `get_frame_size`; the classes `ZstdFile`, `ZstdCompressor`, `ZstdDecompressor` and `ZstdDict`; the `IntEnum`s `CompressionParameter`, `DecompressionParameter` and `Strategy`; and the exception `ZstdError`. Advanced settings are an `options` dict keyed by a parameter enum. It is the first mirrored module whose name holds a dot that is not the first segment of a mirrored package.

## Decision

`Zstd` is injected into every program beside the other injected classes. It has no instances. It is built as `Lzma` is:

- The constants are attributes. The seven functions are messages of the class with `compression.zstd`'s parameters.
- `open` takes a `str`, a `Path` or a `File` already open, and answers a `File`; `ZstdFile` is left out as a name.
- `ZstdCompressor`, `ZstdDecompressor` and `ZstdDict` are POOP types reached as attributes of the class, and their attributes stay attributes, as in Python (ADR 115). `get_frame_info` answers a `FrameInfo` with `decompressed_size` and `dictionary_id`.
- `CompressionParameter`, `DecompressionParameter` and `Strategy` are POOP `IntEnum`s (ADR 103) with the native values, and a parameter answers `bounds()` as in Python.
- `options` is a POOP `dict` from a parameter, or its `int`, to an `int`. A parameter member is handed to zstd as the native member, so zstd's own check that a compressor is not given a decompression parameter still holds. `zstd_dict` is a `ZstdDict` or one of the `(dict, mode)` pairs its `as_*` attributes answer.
- `ZstdError` is mirrored under `Exception`, reached as `Zstd.ZstdError`.
- The disk is reached with no sandbox, as `Path` reaches it (ADR 111).

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks. zstd's own sentences, `Unknown frame descriptor`, `illegal compression level 100; the valid range is [-131072, 22]`, `Only one of level or options should be used.`, pass through as the mirrors `except_` catches; `set_pledged_input_size`'s, which names the message as a call, is reworded.

`no_import` looks a module up by its longest mirrored dotted prefix, where it looked up the first segment alone, and a `from` import also looks up `module.name`.

## Consequences

- `import compression.zstd`, `from compression.zstd import compress` and `from compression import zstd` are answered with `import is forbidden — compression.zstd is already in scope as Zstd, as in Zstd.compress(b"data")`. `import compression` and its other modules keep the general sentence, which lists `Zstd` among the injected names.
- A program's own class named `Zstd` is refused as a shadow of an injected name.
- `tests/test_types/test_zstd.py` holds `Zstd` to `compression.zstd.__all__` less `ZstdFile`, and each enum to its native's members: a name a later Python adds fails it until `Zstd` answers it.
