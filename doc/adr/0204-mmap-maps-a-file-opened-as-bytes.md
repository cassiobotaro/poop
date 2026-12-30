# 204. Mmap maps a file opened as bytes

Date: 2026-12-09

## Status

Accepted

Amended by [245. The thread and descriptor reasons no longer hold](0245-the-thread-and-descriptor-reasons-no-longer-hold.md)

Amended by [355. A descriptor goes where Python takes one](0355-a-descriptor-goes-where-python-takes-one.md)

## Context

A program that changes a few bytes of a large file, or searches one, reads the whole file, changes the copy and writes it back. Python's `mmap` maps the file into memory: the program reads and writes the file's bytes where they lie. `import mmap` is refused (ADR 9).

The project owner asked for the standard library modules that fit POOP and were still left out, `mmap` among them, under the rules set for `Math` (ADR 94). `mmap` has no `__all__`. It holds:

- `mmap.mmap(fileno, length, ...)`, the map, built from a file descriptor, or `-1` for memory no file backs. On Unix the constructor takes `flags`, `prot`, `access`, `offset` and `trackfd`; on Windows `tagname`, `access` and `offset`. `access`, one of `ACCESS_DEFAULT`, `ACCESS_READ`, `ACCESS_WRITE` and `ACCESS_COPY`, is the portable way to say what the map may do.
- A map is a mutable sequence of bytes, subscripted, and a file: `read`, `readline`, `read_byte`, `write`, `write_byte`, `seek`, `tell`, `seekable`, `find`, `rfind`, `flush`, `move`, `resize`, `size`, `close` and `closed`, and a context manager. On Linux it also answers `madvise` and `set_name`.
- `PAGESIZE` and `ALLOCATIONGRANULARITY`, the sizes an `offset` is a multiple of; `error`, which is `OSError`; and the Unix constants `MAP_*`, `PROT_*`, `MADV_*` and `MS_*`.

A POOP program never holds a file descriptor: a `File` has no `fileno`, and `open` is banned.

## Decision

`Mmap` is injected into every program beside the other injected classes. It has no instances. It is built as `Cmd` is (ADR 197): it holds `Mmap.mmap`, the four `ACCESS_*` modes, `PAGESIZE`, `ALLOCATIONGRANULARITY` and `error` as attributes.

- `Mmap.mmap(file, length, access=ACCESS_DEFAULT, offset=0)` maps `file`, a `File` opened as bytes, or `-1` for memory no file backs. POOP reads the descriptor from the `File` itself, so no descriptor reaches the program.
- A map answers every message of Python's that is not Linux's alone, under Python's names, and `len`, `at`, `at_put` and `slice` where Python subscripts it (ADR 9). `With(lambda: m)` closes it, as `with m:` does.
- `Mmap.error` is the `OSError` mirror, as `mmap.error` is `OSError`.

Left out: `flags`, `prot` and `trackfd`, and the `MAP_*`, `PROT_*`, `MADV_*` and `MS_*` constants, which are Unix's; `madvise` and `set_name`, which are Linux's. `access` says what a program needs on every system. A failure keeps `mmap`'s sentence, which names the map and never a call, such as `cannot mmap an empty file` or `mmap closed or invalid`, raised as the mirror of its class. A value of the wrong kind is refused in POOP's words, naming the message (ADR 38).

## Consequences

- `import mmap` is answered with `import is forbidden — mmap is already in scope as Mmap, as in Mmap.mmap(Path("data.bin").open("r+b"), 0)`. The general sentence lists `Mmap`.
- A program's own class named `Mmap` is refused as a shadow of an injected name.
- `Mmap.mmap` is one more way to change the disk, listed in `AGENTS.md`, with no sandbox (ADR 111). The file is opened by `Path`, so it is the same file a program could already write.
- `tests/test_types/test_mmap.py` holds a map to the messages of Python's less Linux's two.
