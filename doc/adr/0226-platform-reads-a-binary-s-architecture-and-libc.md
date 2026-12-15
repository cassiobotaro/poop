# 226. Platform reads a binary's architecture and libc

Date: 2026-12-12

## Status

Accepted

Amends [186. Platform is an injected class mirroring the platform module](0186-platform-is-an-injected-class-mirroring-the-platform-module.md)

## Context

`Platform` left out `architecture` and `libc_ver` (ADR 186). `architecture` runs the `file` program on a binary, the interpreter's by default, and `libc_ver` reads a binary from the disk to find the C library it links. POOP then ran no program and these were the only queries that did.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. POOP runs programs now (ADR 222) and reaches the disk (ADR 111). Neither query hands out the interpreter or its internals: each answers two `str`s.

## Decision

`Platform.architecture(executable=None, bits="", linkage="")` and `Platform.libc_ver(executable=None, lib="", version="", chunksize=16384)` answer `platform`'s `(bits, linkage)` and `(lib, version)` tuples of `str`s. `executable` is a `str` or a `Path`; left out, it is the interpreter running the program, which is Python's default for both. A binary that cannot be read is `OSError`'s mirror, as the disk raises it. A wrong kind is refused in POOP's words (ADR 38): `Platform.libc_ver(chunksize="1")` answers `#libc_ver's chunksize must be an int, got a str`.

The queries of one other system, `system_alias` and the three answer classes stay out, as ADR 186 has them.

## Consequences

- `tests/test_types/test_platform.py` holds `architecture` and `libc_ver` to `platform`'s own answers for the interpreter and for `/bin/sh`.
