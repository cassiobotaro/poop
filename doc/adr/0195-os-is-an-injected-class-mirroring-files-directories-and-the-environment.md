# 195. Os is an injected class mirroring files, directories and the environment

Date: 2026-12-09

## Status

Accepted

Amended by [223. Os starts, replaces, signals and waits for processes](0223-os-starts-replaces-signals-and-waits-for-processes.md)

Amended by [248. Os mirrors the rest of Python's os through one bridge](0248-os-mirrors-the-rest-of-python-s-os-through-one-bridge.md)

Amended by [253. Os and Shutil take a bytes path](0253-os-and-shutil-take-a-bytes-path.md)

Amended by [341. What Python walks is walked in POOP too](0341-what-python-walks-is-walked-in-poop-too.md)

Amended by [355. A descriptor goes where Python takes one](0355-a-descriptor-goes-where-python-takes-one.md)

## Context

`import os` is refused (ADR 9), and so far a POOP program reached the disk through `Path`, `Shutil` and the other modules ADR 111 lists, and ran other programs through `Subprocess` (ADR 194). Python's `os` holds over three hundred names: the working directory, a directory's entries, making, removing and renaming files, the process's environment, `os.path`, and the calls that start, replace, signal or end a process (`fork`, the `exec*` and `spawn*` families, `system`, `popen`, `kill`, `_exit`), besides file descriptors, users, groups and the terminal.

The project owner was asked whether POOP should mirror `os`, and in which form: a restricted `os` holding `getcwd`, `listdir`, `mkdir`, `remove`, `rename`, `environ` and `os.path`, with no `fork`, `exec` or `system`, since `Subprocess` already runs other programs. The owner chose that form.

`os.path` is `posixpath` on every system POOP runs on. Its `__all__` holds forty-three names. `sameopenfile` takes a file descriptor and `samestat` two `stat` results, which POOP does not hand out under those names. Python 3.15 deprecates `commonprefix` for `commonpath`. `ALLOW_MISSING` and `ALL_BUT_LAST` are values for `realpath`'s `strict`, besides `True` and `False`.

`os.environ` is a mapping of `str`s to `str`s whose writes change the process's own environment, so a program run afterwards sees them.

## Decision

`Os` is injected into every program beside the other injected classes. It has no instances. It is built as `Platform` is (ADR 186), with `path` as a class attribute, as `Urllib.parse` is.

- `Os.getcwd()`, `Os.listdir(path=".")`, `Os.mkdir(path, mode=0o777)`, `Os.remove(path)` and `Os.rename(src, dst)` take a `str` or a `Path` and answer as `os` does: a `str`, a `list` of `str`s, or none. A failure is `OSError`'s mirror, worded as the disk words it (ADR 111): `No such file or directory: 'notes.txt'`. `dir_fd`, `src_dir_fd` and `dst_dir_fd` are not taken.
- `Os.environ` is the process's environment, one object, read and written with `Dict`'s spelling: `at`, `at_put`, `includes`, `get`, `setdefault`, `pop`, `keys`, `values`, `items`, `len`, and `copy`, which answers a `dict` of the environment as it is. Keys and values are `str`s; anything else is refused in POOP's words. A missing key is `KeyError`, `Os.environ has no key 'HOME'`. A write changes the process's environment, as in Python, so `Subprocess` passes it on.
- `Os.path` is `os.path`, a class with no instances: every name in `posixpath.__all__` but `sameopenfile`, `samestat`, `commonprefix`, `ALLOW_MISSING` and `ALL_BUT_LAST`. Its functions take `str`s or `Path`s and answer `str`s, `tuple`s of `str`s, `bool`s or numbers; its constants (`sep`, `curdir`, `pardir`, `extsep`, `altsep`, `pathsep`, `defpath`, `devnull`, `supports_unicode_filenames`) are values. `realpath`'s `strict` is a `bool`.

Left out: every other name of `os`, among them `fork`, `exec*`, `spawn*`, `system`, `popen`, `kill`, `abort` and `_exit`, so `Os` starts, replaces, signals or ends no process; `makedirs`, `rmdir`, `scandir`, `walk`, `stat` and the rest of the disk, which `Path` and `Shutil` already reach; `getenv` and `putenv`, which `environ` replaces; and file descriptors, users, groups and the terminal.

## Consequences

- POOP reaches the disk through `Os` too, with no sandbox, as ADR 111 lets `Path` do. A change to `Os.environ` reaches every program `Subprocess` runs afterwards.
- `Os` holds nothing that runs a program: `Subprocess` (ADR 194) stays the one way, from a list of words and never through a shell.
- `import os`, `import os.path` and `from os import getcwd` are answered with `import is forbidden — os is already in scope as Os, as in Os.getcwd()`. The general sentence lists `Os` among the injected names, and the tests that held it with `import os` now use `import sys`.
- A program's own class named `Os` is refused as a shadow of an injected name.
- `tests/test_types/test_os.py` holds `Os` to the seven names above and `Os.path` to `posixpath.__all__` minus the five left out, so a name a later Python adds to `os.path` fails the suite instead of going unmirrored.
