# 131. Fnmatch is an injected class mirroring the fnmatch module

Date: 2026-12-08

## Status

Accepted

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. A POOP program that keeps the `.py` names of a list, or checks a name against a shell-style pattern, writes the matching by hand or builds a regular expression, and `import fnmatch` is refused (ADR 9).

The project owner asked for `fnmatch` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `str` has no `fnmatch`, so the functions cannot be messages of the text.

`fnmatch` matches names only: it never reads the disk, so it needs none of the file access `glob` does.

## Decision

`Fnmatch` is injected into every program beside the other injected classes. It has no instances.

Every name in Python 3.15's `fnmatch.__all__` is a message of the class, under that name and with `fnmatch`'s parameters:

- `fnmatch` and `fnmatchcase` take a name and a pattern and answer a `bool`. `fnmatch` folds case as the platform does, as Python's does.
- `filter` and `filterfalse` take a collection of names and a pattern and answer a `list` of the names that match, or that do not.
- `translate` takes a pattern and answers the `str` of a regular expression, which `Re` takes.

Names and patterns are `str` or `bytes`, as in Python; `translate` takes a `str` only, since Python's answers a decoding error for a `bytes`.

Refusals follow ADR 38 and ADR 94: a wrong kind in POOP's words (`#fnmatch's name must be a str or a bytes, got an int`, `#filter expects a collection, got an int`), rather than CPython's `expected str, bytes or os.PathLike object, not int`, which names a protocol POOP has no word for. A `str` name against a `bytes` pattern raises `fnmatch`'s own sentence as the mirror: `TypeError: cannot use a bytes pattern on a string-like object`.

## Consequences

- `import fnmatch` is answered with `import is forbidden — fnmatch is already in scope as Fnmatch, as in Fnmatch.fnmatch("poop.py", "*.py")`. The general sentence lists `Fnmatch` among the injected names.
- A program's own class named `Fnmatch` is refused as a shadow of an injected name.
- `tests/test_types/test_fnmatch.py` holds `Fnmatch` to `fnmatch.__all__`: a function a later Python adds fails it until `Fnmatch` answers it.
