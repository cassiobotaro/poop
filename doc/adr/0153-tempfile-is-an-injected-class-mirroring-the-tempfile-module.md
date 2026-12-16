# 153. Tempfile is an injected class mirroring the tempfile module

Date: 2026-12-08

## Status

Accepted

Amended by [218. Tempfile.mkstemp answers a descriptor and a path](0218-tempfile-mkstemp-answers-a-descriptor-and-a-path.md)

## Context

ADR 111 let a POOP program reach the disk through `Path`, with no sandbox, and ADR 121 let `Gzip.open` answer the same `File` that `Path.open` answers. A program that needs a scratch file or directory, for a test, a download or an archive it unpacks, picks a name by hand and removes it by hand, and `import tempfile` is refused (ADR 9).

The project owner asked for `tempfile` under the rules set for `Math` (ADR 94). `tempfile.__all__` holds three functions that open a file (`TemporaryFile`, `NamedTemporaryFile`, `SpooledTemporaryFile`), the class `TemporaryDirectory`, `mkstemp`, which answers an operating-system file descriptor and a name, `mkdtemp` and `mktemp`, the four `gettemp*` functions, the constant `TMP_MAX` and the setting `tempdir`.

## Decision

`Tempfile` is injected into every program beside the other injected classes. It has no instances.

- `TemporaryFile`, `NamedTemporaryFile` and `SpooledTemporaryFile` are messages of the class with `tempfile`'s parameters, and answer a `File`, binary when the mode holds `b`, as `Path.open` answers one. A named file's `name` is its path.
- `TemporaryDirectory` is a POOP type, reached as an attribute of the class and built by calling it. `name` is an attribute and `cleanup` a message. As a context manager for `With`, it hands its body the directory's name, as Python's `with` binds it, and removes the directory when the body ends.
- `mkdtemp`, `mktemp` and the `gettemp*` functions answer what Python's answer, a `str` or a `bytes`; `TMP_MAX` is an `int` attribute.
- `dir` is a `str` or a `Path`, and a flag is a `bool`.
- `mkstemp` is left out. The descriptor it answers is an `int` no POOP message reads, writes or closes, so the file it opens would stay open; `NamedTemporaryFile(delete=False)` answers the same file as a `File`.
- `tempdir` is left out. It is the module's setting, which `gettempdir` reads.
- The disk is reached with no sandbox, as `Path` reaches it (ADR 111).

A wrong kind is refused in POOP's words, naming the message and the argument (`#mkdtemp's dir must be a str or a path, got an int`), as ADR 38 asks. A failure on the disk is worded as `Path`'s are.

## Consequences

- `import tempfile` is answered with `import is forbidden — tempfile is already in scope as Tempfile, as in Tempfile.TemporaryFile()`. The general sentence lists `Tempfile` among the injected names.
- A program's own class named `Tempfile` is refused as a shadow of an injected name.
- `tests/test_types/test_tempfile.py` holds `Tempfile` to `tempfile.__all__` less `mkstemp` and `tempdir`: a name a later Python adds fails it until `Tempfile` answers it.
