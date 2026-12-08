# 231. Filecmp is an injected class mirroring the filecmp module

Date: 2026-12-08

## Status

Accepted

## Context

A POOP program that checks whether two files hold the same bytes, or which files two directories do not share, reads both sides itself, and `import filecmp` is refused (ADR 9).

The project owner asked for `filecmp` under the rules set for `Math` (ADR 94). `filecmp.__all__` holds `cmp`, `cmpfiles`, `clear_cache`, the class `dircmp` and the list `DEFAULT_IGNORES`. A `dircmp` computes its fields when they are first read, as Python attributes.

## Decision

`Filecmp` is injected into every program beside the other injected classes. It has no instances. It is built as `Shutil` is (ADR 217).

- `cmp(f1, f2, shallow)` answers a `bool`, and `cmpfiles(a, b, common, shallow)` a `tuple` of three `list`s of names: those alike, those that differ, and those that could not be compared. A file or a directory is a `str` or a `Path`.
- `dircmp(a, b, ignore, hide, *, shallow)` answers a POOP type with the name Python gives it. Its fields are attributes, read as Python's are (ADR 115): `left` and `right` answer the side as the program gave it, the name fields answer `list`s of `str`s, and `subdirs` a `Dict` of names to `dircmp`s. `report`, `report_partial_closure` and `report_full_closure` print what Python's print and answer `None`.
- `clear_cache` answers `None`, and `DEFAULT_IGNORES` is a `list` of `str`s.
- The disk is reached with no sandbox, as `Path` reaches it (ADR 111), and a failure on it is worded as `Path`'s are.

Nothing of `filecmp.__all__` is left out.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Filecmp.cmp(5, "a")` answers `#cmp expects a str or a path, got an int`.

## Consequences

- `import filecmp` is answered with `import is forbidden — filecmp is already in scope as Filecmp, as in Filecmp.cmp("a.txt", "b.txt")`. The general sentence lists `Filecmp` among the injected names.
- A program's own class named `Filecmp` is refused as a shadow of an injected name.
- `dircmp` keeps Python's lower-case name, as `deque` and `namedtuple` do, since it is reached as `Filecmp.dircmp` and never injected on its own.
- `tests/test_types/test_filecmp.py` holds `Filecmp` to `filecmp.__all__`: a name a later Python adds fails it until `Filecmp` answers it.
