# 267. Stat is an injected class mirroring the stat module

Date: 2026-12-08

## Status

Accepted

## Context

A POOP program reads a file's mode from `Path(...).stat().st_mode` (ADR 111), an `int` whose bits say what kind of file it is and who may read, write or run it. Python names those bits in the `stat` module, with `S_ISDIR`, `S_IRWXU` and `filemode`, and `import stat` is refused (ADR 9).

The project owner asked for `stat` under the rules set for `Math` (ADR 94). `stat` has no `__all__`. Its public names are about eighty constants, a dozen functions over a mode (`S_IMODE`, `S_IFMT` and the ten `S_IS*` tests) and `filemode`. The pure `stat.py` defines every one of them on every platform, and the C module `_stat` replaces them where it can; it reads a mode as a C unsigned integer, so a negative or too large one is answered with `OverflowError` in C's words.

## Decision

`Stat` is injected into every program beside the other injected classes. It has no instances. It is built as `Zlib` is (ADR 125): the constants are `Int` attributes of the class, and the functions are messages of the class, under `stat`'s names.

- Every constant, `S_IF*`, `S_I*` permission bits, `ST_*` indexes, `UF_*` and `SF_*` flags, `FILE_ATTRIBUTE_*` and `STATX_ATTR_*`, answers an `int`.
- `S_IMODE(mode)` and `S_IFMT(mode)` answer an `int`; the `S_IS*` tests answer a `bool`; `filemode(mode)` answers a `str`, as `ls -l` spells the mode.

Nothing of the module is left out.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Stat.filemode("x")` answers `#filemode's mode must be an int, got a str`. A negative mode answers `OverflowError: #S_IFMT's mode must not be negative, got -1`, and one too large for the platform `OverflowError: #filemode's mode is too large, got ...`, in place of C's sentences.

## Consequences

- `import stat` is answered with `import is forbidden — stat is already in scope as Stat, as in Stat.filemode(Path("a.txt").stat().st_mode)`. The general sentence lists `Stat` among the injected names.
- A program's own class named `Stat` is refused as a shadow of an injected name.
- `tests/test_types/test_stat.py` holds `Stat` to the public names of `stat`: a name a later Python adds fails it until `Stat` answers it.
