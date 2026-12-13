# 213. Mimetypes is an injected class mirroring the mimetypes module

Date: 2026-12-08

## Status

Accepted

Amended by [335. A flag takes an int, as Python's do](0335-a-flag-takes-an-int-as-python-s-do.md)

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. A POOP program that serves files through `Http.server` (ADR 200), attaches a file to an `Email` or sorts a folder by kind has to tell a file's type from its name, and `import mimetypes` is refused (ADR 9).

The project owner asked for `mimetypes` under the rules set for `Math`: the module is a class, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `str` and `Path` have no `guess_type`.

`mimetypes.__all__` holds seven functions, the `MimeTypes` class and six names of module state: `types_map`, `common_types`, `encodings_map` and `suffix_map`, the tables the functions read, and `knownfiles` and `inited`. The functions work on one table the module keeps for the process; `add_type` and `init` change it, and `init` and `read_mime_types` read files from the disk.

## Decision

`Mimetypes` is injected into every program beside the other injected classes. It has no instances.

- `guess_type`, `guess_file_type`, `guess_extension`, `guess_all_extensions`, `add_type`, `init` and `read_mime_types` are messages of the class with `mimetypes`'s parameters. `guess_type` and `guess_file_type` answer a `tuple` of the type and the encoding, each a `str` or `None`; `guess_extension` a `str` or `None`; `guess_all_extensions` a `list` of `str`s; `read_mime_types` a `dict` or `None`; `add_type` and `init` answer `None`.
- A name or a file is a `str` or a `Path`. `init` and `read_mime_types` read the files they are given with no sandbox, as `Path` does (ADR 111), and a file that cannot be read fails as `Path`'s reads do.
- `strict` is a `bool`; CPython reads any value as a truth value, and POOP has no truthiness.
- The `MimeTypes` class is left out. It is a table of a program's own, and a program that needs one more type teaches the module's table with `add_type`.
- The six names of module state are left out. They are the table the functions consult, a mutable `dict` a program would change behind `add_type`'s back; what a program asks of the table, it asks through the functions.

A wrong kind is refused in POOP's words, naming the message (`#guess_type expects a str or a path, got an int`), as ADR 38 asks; CPython's `expected str, bytes or os.PathLike object, not int` names a protocol, and `guess_extension(5)` fails inside the module as `'int' object has no attribute 'lower'`.

## Consequences

- `import mimetypes` is answered with `import is forbidden — mimetypes is already in scope as Mimetypes, as in Mimetypes.guess_type("page.html")`. The general sentence lists `Mimetypes` among the injected names.
- A program's own class named `Mimetypes` is refused as a shadow of an injected name.
- `add_type` and `init` change the table for every program the process runs, as in Python.
- `tests/test_types/test_mimetypes.py` holds `Mimetypes` to `mimetypes.__all__` less the names left out: a function a later Python adds fails it until `Mimetypes` answers it.
