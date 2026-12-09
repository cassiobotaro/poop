# 109. Hashlib is an injected class mirroring the hashlib module

Date: 2026-12-07

## Status

Accepted

Amended by [290. What was left out for want of files, warnings or the machine is mirrored](0290-what-was-left-out-for-want-of-files-warnings-or-the-machine-is-mirrored.md)

## Context

A POOP program cannot compute a digest. `import hashlib` is refused (ADR 9), and `obj.hash()` is Python's `hash()`, which is neither stable across runs nor a digest. ADRs 94 to 100 and 110 mirror other modules and leave every further one to its own decision.

The project owner asked for `hashlib`, built as the other modules are, under two rules. A module's constants are attributes, as in Python. A POOP type answers a message only if Python's own type has the equivalent builtin or method. Python's `bytes` has no digest method.

`hashlib` answers objects of its own. The fixed-size constructors (`sha256` and its siblings) answer a `_hashlib.HASH`, `shake_128` and `shake_256` a `_hashlib.HASHXOF`, whose `digest` takes a length. `blake2b` and `blake2s` are classes, built with eleven BLAKE2 parameters and carrying four size constants. `algorithms_guaranteed` and `algorithms_available` are sets of names. `file_digest` reads a file object. The constructors' `string` keyword is a deprecated alias of `data`.

## Decision

`Hashlib` is injected into every program beside the other mirrored modules. It has no instances.

Every name of Python 3.15's `hashlib.__all__` but `file_digest` is on `Hashlib`, with Python's parameters but `string`: the twelve fixed constructors, `new`, `pbkdf2_hmac` and `scrypt` as messages, and `blake2b`, `blake2s`, `algorithms_guaranteed` and `algorithms_available` as attributes.

A hash object is a POOP type named as Python's: `HASH`, `HASHXOF`, `blake2b` or `blake2s`. Each answers `update`, `digest`, `hexdigest` and `copy`, and Python's data attributes as read-only attributes (`h.name`, `h.digest_size`, `h.block_size`), as the project owner ruled for every POOP type. A `HASHXOF`'s `digest` and `hexdigest` take the length. `HASH` and `HASHXOF` cannot be built by a program, as in Python. `blake2b` and `blake2s` can, and their size constants are attributes. `update` answers `none` (ADR 29).

Data is a `bytes`, `bytearray` or `memoryview`. A digest is a `bytes`, a hex digest a `str`.

`algorithms_guaranteed` and `algorithms_available` are `frozenset`s of `str`. They are built once and every program in the process shares them, so a program cannot change them for the next.

Nothing is added to `Bytes`.

Refusals follow ADR 38: a wrong kind of argument in POOP's words (`#sha256's data must be a bytes-like object, got a str`), and a wrong value in `hashlib`'s sentence, raised as the mirror (`ValueError: unsupported hash algorithm nope`).

## Consequences

- `import hashlib` is answered with `import is forbidden — hashlib is already in scope as Hashlib, as in Hashlib.sha256(b"poop")`.
- A program hashes text by encoding it first, `Hashlib.sha256("poop".encode())`, as in Python.
- `Hashlib.algorithms_available.add("x")` fails where Python's set would take it.
- `algorithms_available` depends on the OpenSSL that Python was built with, as in Python.
- A program cannot hash a file, as it cannot read one.
- A name a later Python adds to `hashlib.__all__`, or a method to a hash object, fails `tests/test_types/test_hashlib.py` until POOP answers it.
