# 218. Tempfile.mkstemp answers a descriptor and a path

Date: 2026-12-12

## Status

Accepted

Amends [153. Tempfile is an injected class mirroring the tempfile module](0153-tempfile-is-an-injected-class-mirroring-the-tempfile-module.md)

Amended by [252. A flag takes an int, as Python's do](0252-a-flag-takes-an-int-as-python-s-do.md)

## Context

ADR 153 left `mkstemp` out of `Tempfile`. It answers an operating-system file descriptor, an `int`, and no POOP message read, wrote or closed one, so the file it opened would stay open; `NamedTemporaryFile(delete=False)` answers the same file as a `File`.

A descriptor is an `int`, and handing a program an `int` hands it no native object. Whether a program can use it is a question about `Os`, not about `tempfile`: Python's `mkstemp` answers the same pair whatever the program does with it next. Leaving the function out because a neighbouring module was thin was a premise POOP added.

## Decision

`Tempfile.mkstemp(suffix=None, prefix=None, dir=None, text=False)` creates the file as Python's `tempfile.mkstemp` does, open for reading and writing and readable only by its owner, and answers a `tuple` of its descriptor, an `int`, and its path, a `str`. `suffix` and `prefix` are `str`s, `dir` a `str` or a `Path`, and `text` a `bool`, as for the other functions of `Tempfile`.

A wrong kind is refused in POOP's words, as ADR 38 asks: `Tempfile.mkstemp(text=1)` answers `#mkstemp's text must be a bool, got an int`. A failure on the disk is worded as `Path`'s are: a `dir` that does not exist is `FileNotFoundError`.

## Consequences

- `tests/test_types/test_tempfile.py` holds `Tempfile` to `tempfile.__all__` less `tempdir`.
- The descriptor stays open until it is closed, as in Python. `Os` has no `write`, `read`, `close` or `fdopen` yet, so a POOP program reaches the file through its path and cannot close the descriptor; the process closes it when it ends. When `Os` takes the descriptor functions, `mkstemp`'s answer works with them unchanged.
- The path is a `str` only: as for `mkdtemp`, a `bytes` `suffix`, `prefix` or `dir` is refused as a wrong kind.
