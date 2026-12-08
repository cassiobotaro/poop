# 264. Wave is an injected class mirroring the wave module

Date: 2026-12-08

## Status

Accepted

## Context

A POOP program that reads or writes a WAV file, the uncompressed audio format most tools read and write, has no spelling for it, and `import wave` is refused (ADR 9). The project owner asked for `wave` under the rules set for `Math` (ADR 94): the module is a class, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. ADR 214 mirrored `bz2`, whose `open` takes a name, a `Path` or a `File`, and reaches the disk with no sandbox (ADR 111).

`wave.__all__` holds `open`, the exception `Error`, the reader and writer classes `Wave_read` and `Wave_write` that `open` answers, and the format constants `WAVE_FORMAT_PCM`, `WAVE_FORMAT_IEEE_FLOAT` and `WAVE_FORMAT_EXTENSIBLE`. A Python writer dropped unclosed closes itself when collected; a failure then, such as a writer never told its channels, is printed as an `Exception ignored` traceback through `wave`'s own lines.

## Decision

`Wave` is injected into every program beside the other injected classes. It has no instances.

- `open` is a message of the class with `wave`'s parameters. It takes a `str`, a `Path` or a `File` opened as bytes, an `Io.BytesIO` included, and answers a `Wave_read` or a `Wave_write` as its mode says.
- `Wave_read` and `Wave_write` are POOP types, reached as attributes of the class and built by calling them with the same file: `Wave.Wave_read(Path("tone.wav"))`. They answer `wave`'s messages under their names. `getparams` answers a named tuple whose fields are attributes, and `setparams` takes a `tuple` or a `list` of six values, or seven with the format. Both are context managers for `With`, which closes them.
- `getfp` and `initfp` have no POOP form: the first hands out the file a program already holds or that `wave` opened for it, and the second is how the constructor starts.
- `Error` is a mirror of `wave.Error` that `except_` catches, and the three format constants are `int`s, all attributes of the class.
- A `Wave_write` collected unclosed is closed as Python's is, and a failure then is dropped instead of printed through `wave`'s lines.
- The disk is reached with no sandbox, as `Path` reaches it (ADR 111).

A wrong kind is refused in POOP's words, naming the message (`#open expects a str, a path or a file opened as bytes, got an int`), as ADR 38 asks. `wave`'s own sentences name the file or its parameters, `file does not start with RIFF id`, `bad # of channels`, `position not in range`, and pass through as `Wave.Error`; a file that ends too soon is an `EOFError`, and a failure on the disk is worded as `Path`'s are.

## Consequences

- `import wave` is answered with `import is forbidden — wave is already in scope as Wave, as in Wave.open("tone.wav")`. The general sentence lists `Wave` among the injected names.
- A program's own class named `Wave` is refused as a shadow of an injected name.
- `tests/test_types/test_wave.py` holds `Wave` to `wave.__all__`: a name a later Python adds fails it until `Wave` answers it.
