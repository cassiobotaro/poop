# 127. Glob is an injected class mirroring the glob module

Date: 2026-12-08

## Status

Accepted

Amended by [355. A descriptor goes where Python takes one](0355-a-descriptor-goes-where-python-takes-one.md)

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. ADR 111 gave POOP the disk through `Path`, with no sandbox, as Python has it. `Path.glob` and `Path.rglob` match names under one directory and answer paths, but a program that ports `glob.glob("**/*.py", recursive=True)` has to rewrite it, and `import glob` is refused (ADR 9).

The project owner asked for `glob` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `str` has no `glob`, so the functions cannot be messages of the text.

## Decision

`Glob` is injected into every program beside the other injected classes. It has no instances.

Every name in Python 3.15's `glob.__all__` is a message of the class, under that name and with `glob`'s parameters:

- `glob` answers a `list` of the matching names, and `iglob` a one-shot iterator over them. Each name is a `str`, or a `bytes` when the pattern is one, as in Python. `recursive` and `include_hidden` are keyword-only, as in Python. `root_dir` is a `str`, a `bytes` or a `Path`.
- `escape` answers the name with its pattern characters escaped.
- `translate` answers the `str` of a regular expression, which `Re` takes, with `recursive`, `include_hidden` and `seps`.

`glob` and `iglob` read the disk as `Path` does: nothing confines them (ADR 111). A failure on the disk is worded as `Path` words it, though Python's `glob` answers no match for a missing directory and so rarely raises one.

`dir_fd` is left out. It takes a file descriptor, and POOP has no way to open one.

The pattern is a `str` or a `bytes`, never a `Path`: Python's `glob` slices its pattern and answers `'PosixPath' object is not subscriptable`, so POOP refuses a path first, in its own words.

Refusals follow ADR 38 and ADR 94: a wrong kind in POOP's words (`#glob's root_dir must be a str, a bytes or a path, got an int`, `#translate's pattern must be a str, got a bytes`). A `str` pattern under a `bytes` `root_dir` raises `glob`'s own sentence as the mirror: `TypeError: cannot use a string pattern on a bytes-like object`.

## Consequences

- `import glob` is answered with `import is forbidden — glob is already in scope as Glob, as in Glob.glob("*.txt")`. The general sentence lists `Glob` among the injected names.
- A program's own class named `Glob` is refused as a shadow of an injected name.
- A POOP program that lists files can delete what it finds with `Path`, with no guard, as a Python program can.
- `tests/test_types/test_glob.py` holds `Glob` to `glob.__all__`: a function a later Python adds fails it until `Glob` answers it.
