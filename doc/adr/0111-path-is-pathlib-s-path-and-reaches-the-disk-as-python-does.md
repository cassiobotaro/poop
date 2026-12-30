# 111. Path is pathlib's Path and reaches the disk as Python does

Date: 2026-12-07

## Status

Accepted

Amends [79. TimeoutError is mirrored under an OSError kept only as its parent](0079-timeout-error-is-mirrored-under-an-os-error-kept-only-as-its-parent.md)

Amended by [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

Amended by [356. A file answers every message of Python's files](0356-a-file-answers-every-message-of-python-s-files.md)

## Context

A POOP program has no way to read or write a file. Its only channels are `"prompt".input()` and `obj.print()`. `no_open` refuses `open` (ADR 9), `import pathlib` is refused, and `MIGRATION.md` listed `open(...)`, `pathlib` and `io` under *What has no recipe*. ADR 100 left `json.dump` and `json.load` out for the same reason.

The project owner chose to give POOP file I/O through `pathlib`. Three scopes were weighed: the pure paths alone (`PurePath`, which never touches the disk and keeps the language without I/O), the whole of `Path`, and nothing. The owner chose the whole of `Path`.

How far a program may reach was weighed next: confined to the directory it starts in, with every path resolved and checked; allowed only behind a command-line flag; both; or with no restriction, as in Python. A confinement is a guard against mistakes and not a security boundary, since a symlink swapped between the check and the call escapes it. The owner chose no restriction.

## Decision

`Path` is injected into every program beside the other injected names. It is the class of concrete paths, as `from pathlib import Path` makes it in Python: `Path("data") / "in.txt"`, `Path.cwd()`, `Path.home()`, `Path.from_uri(uri)`.

A path answers every public method of Python's `Path` under its name and parameters, except `with_segments`, the hook a subclass overrides, and `parser`, a module. Python's properties are read-only attributes, as in Python: `p.name`, `p.suffix`, `p.suffixes`, `p.stem`, `p.parent`, `p.parents`, `p.parts`, `p.anchor`, `p.drive`, `p.root`. That follows ADR 114: a data attribute or property in Python is an attribute in POOP too.

A path reaches the disk as Python's does. Nothing confines it: a program reads, writes and deletes what the user running it can.

`p.open(mode, buffering, encoding, errors, newline)` answers a `File`, which reads and writes `str` in text mode and `bytes` in binary mode, walks its lines with every collection message, has `name`, `mode`, `encoding` and `closed` as attributes, and is a context manager for `With`, which closes it. The builtin `open` stays refused, and `no_open` names `Path("data.txt").open()`.

`iterdir`, `glob`, `rglob` and `walk` answer a one-shot iterator. `walk` answers `(dirpath, dirnames, filenames)` tuples. Top-down, a program prunes the walk by removing names from `dirnames`, as in Python. `stat` answers a `stat_result` whose fields are read-only attributes (`st.st_size`), and `info` answers a `PathInfo`.

`PurePath`, `PurePosixPath` and `PureWindowsPath` are attributes of `Path`. They answer the methods that never touch the disk. `as_uri` is a message of `Path` alone, since Python 3.15 deprecates it on the pure paths.

Five classes of the `OSError` subtree are mirrored under `OSError`'s mirror, as ADR 34 mirrors the builtins: `FileNotFoundError`, `FileExistsError`, `PermissionError`, `IsADirectoryError` and `NotADirectoryError`. A failure on the disk is raised as the mirror of CPython's class, worded as CPython's sentence without the `[Errno N]` prefix: `No such file or directory: 'in.txt'`. `pathlib.UnsupportedOperation` is `Path.UnsupportedOperation`, under `NotImplementedError`'s mirror.

## Consequences

- POOP has file I/O, and the "no file I/O" non-goal in `AGENTS.md` and `MIGRATION.md` is gone. A POOP program that deletes files does so with no guard, as a Python program does.
- `OSError` is no longer only `TimeoutError`'s parent: `except_(OSError, h)` catches a failure on the disk too.
- `import pathlib` is answered with `import is forbidden — pathlib is already in scope as Path, as in Path("data.txt")`.
- A program's own class named `Path` is refused as a shadow of an injected name.
- `Json.dump` and `Json.load` become possible with a `File` and are left for a later decision.
- A method a later Python adds to `pathlib.Path` fails `tests/test_types/test_path.py` until POOP answers it.
