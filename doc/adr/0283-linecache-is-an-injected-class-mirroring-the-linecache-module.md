# 283. Linecache is an injected class mirroring the linecache module

Date: 2026-12-09

## Status

Accepted

## Context

A program that quotes a file by line number, as an error report or a tool that reads a log does, reads the whole file and splits it each time. Python's `linecache` reads a file once, keeps its lines, and answers one of them. `import linecache` is refused (ADR 9).

The project owner asked for the standard library modules that fit POOP and were still left out, `linecache` among them, under the rules set for `Math` (ADR 94). `linecache.__all__` holds four names:

- `getline(filename, lineno, module_globals=None)` answers the line, with its newline, or `""` when the file or the line is not there.
- `checkcache(filename=None)` drops the lines of a file, or of every file, that changed on disk.
- `clearcache()` drops them all.
- `lazycache(filename, module_globals)` records a module's loader, so that the module's source is read from the loader later. `getline`'s `module_globals` does the same.

POOP keeps the source of its own programs out of `linecache` (ADR 93), so the cache a program reads holds only the files it asks for and those Python reads for its own tracebacks.

## Decision

`Linecache` is injected into every program beside the other injected classes. It has no instances. It is built as `Keyword` is (ADR 270): the module's functions are messages of the class.

- `getline(filename, lineno)` answers a `str`. `filename` is a `str` or a `Path`, as in `Path`'s own messages, and `lineno` an `int`.
- `checkcache(filename=None)` and `clearcache()` answer none.

`lazycache` and `module_globals` are left out: both take a module's globals to find its loader, and a POOP program has no modules and no loader to hand over.

`getline` keeps Python's answer for what is not there, the empty `str`, rather than raising: a program tells a missing line from an empty one by the newline every line read keeps. A relative name that is not found from the working directory is looked up along Python's `sys.path`, as in Python. The disk is reached with no sandbox (ADR 111), as `Path` reaches it.

## Consequences

- `import linecache` is answered with `import is forbidden — linecache is already in scope as Linecache, as in Linecache.getline("notes.txt", 1)`. The general sentence lists `Linecache`.
- A program's own class named `Linecache` is refused as a shadow of an injected name.
- `Linecache.getline` is one more way to read the disk, listed in `AGENTS.md` beside `Path` and `Os`.
- `tests/test_types/test_linecache.py` holds `Linecache` to `linecache.__all__` less `lazycache`.
