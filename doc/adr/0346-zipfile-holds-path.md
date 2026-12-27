# 346. Zipfile holds Path

Date: 2026-12-27

## Status

Accepted

Amends [155. Zipfile is an injected class mirroring the zipfile module](0155-zipfile-is-an-injected-class-mirroring-the-zipfile-module.md)

## Context

ADR 155 left out `zipfile.Path`, as a second path type over members that `ZipFile`'s messages already read and write. `namelist` answers names alone, though: listing one directory of an archive, walking a tree in it or matching `docs/**/*.md` was the program's to write over `str`s. The project owner chose to bring it in.

## Decision

`Zipfile.Path(root, at="")` mirrors Python's. `root` is an archive as `ZipFile` takes one, or a `ZipFile` already open, and `at` a member's name.

- `/` and `joinpath` answer another `Path` of the same class. `iterdir`, `glob` and `rglob` answer an iterator of them.
- `name`, `stem`, `suffix`, `suffixes`, `filename`, `parent`, `root` and `at` are attributes. The `parent` of the root and every `filename` are paths on the disk.
- `read_text`, `read_bytes`, `open`, `exists`, `is_dir`, `is_file`, `is_symlink`, `match` and `relative_to` are messages. `open` takes `encoding`, `errors`, `newline` and `pwd`, and answers a `File`.
- Two are equal when they name the same member of the same open archive, as in Python.
- What the root of an archive with no name is asked about its name is refused with `an archive opened from a file with no name has no path of its own`, where Python's sentence is about `os.PathLike`.

`PyZipFile` stays out.

## Consequences

- `tests/test_types/test_zipfile.py` holds `Zipfile` to `zipfile.__all__` less `PyZipFile`.
- A program's subclass answers paths of its own class, and what it overrides is what Python's code asks.
