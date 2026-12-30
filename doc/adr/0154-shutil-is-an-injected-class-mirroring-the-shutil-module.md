# 154. Shutil is an injected class mirroring the shutil module

Date: 2026-12-08

## Status

Accepted

Amended by [253. Os and Shutil take a bytes path](0253-os-and-shutil-take-a-bytes-path.md)

Amended by [355. A descriptor goes where Python takes one](0355-a-descriptor-goes-where-python-takes-one.md)

## Context

ADR 111 let a POOP program reach the disk through `Path`, with no sandbox. `Path` copies nothing and removes only an empty directory, so a program that copies a tree, removes a directory with what it holds, packs a folder into an archive or finds a program on the `PATH` writes the walk by hand, and `import shutil` is refused (ADR 9).

The project owner asked for `shutil` under the rules set for `Math` (ADR 94). `shutil.__all__` holds functions that copy, move and remove files and trees, make and unpack archives, change a file's owner, find a command, and measure a disk and a terminal; four functions that register and unregister archive formats; and three exceptions. `copytree` and `move` take a function to copy one file, `copytree` a function that chooses the names to leave out, and `rmtree` a function to call on each failure.

## Decision

`Shutil` is injected into every program beside the other injected classes. It has no instances.

- Every function of `shutil.__all__` but the four that register formats is a message of the class with `shutil`'s parameters. A path is a `str` or a `Path`; a file for `copyfileobj` is a `File`; a flag is a `bool`.
- `copy`, `copy2`, `copyfile`, `copytree` and `move` answer the destination as Python does, a `str` or a `Path` as the program gave it.
- `ignore` and `copy_function` are blocks: `ignore` is called with the directory's name and the `list` of its names and answers a collection of the names to leave out, and `copy_function` with a source and a destination. `ignore_patterns` answers such a block.
- `disk_usage` and `get_terminal_size` answer named tuples, as in Python, with `total`, `used` and `free`, and `columns` and `lines`.
- `Error`, `SameFileError` and `SpecialFileError` are mirrored under `OSError`, `SameFileError` under `Error`, and reached as attributes of the class.
- The disk is reached with no sandbox, as `Path` reaches it (ADR 111).

Left out:

- `register_archive_format`, `unregister_archive_format`, `register_unpack_format` and `unregister_unpack_format`. They hand `shutil` a function of the program's own to keep for the process and call with native arguments.
- `rmtree`'s `onerror` and `onexc`, which hand a block the native `os` function that failed and, for `onerror`, a traceback triple; `ignore_errors` is the spelling that remains. `dir_fd`, here and in `chown`, which is an operating-system descriptor no POOP message reads. `make_archive`'s `logger`, a `logging.Logger`.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks. A failure on the disk is worded as `Path`'s are; `shutil`'s own sentences, `'a.txt' and 'a.txt' are the same file`, `unknown archive format 'nope'`, pass through as their mirrors.

## Consequences

- `import shutil` is answered with `import is forbidden — shutil is already in scope as Shutil, as in Shutil.copy("a.txt", "b.txt")`. The general sentence lists `Shutil` among the injected names.
- A program's own class named `Shutil` is refused as a shadow of an injected name.
- A program can remove a whole tree in one message. That is the reach ADR 111 already gave `Path`, one file at a time.
- `tests/test_types/test_shutil.py` holds `Shutil` to `shutil.__all__` less the four registering functions: a name a later Python adds fails it until `Shutil` answers it.
