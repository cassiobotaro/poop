# 260. Hmac is an injected class mirroring the hmac module

Date: 2026-12-08

## Status

Accepted

## Context

A POOP program cannot compute a keyed digest. `import hmac` is refused (ADR 9), and `Hashlib` (ADR 109) answers plain hashes and `pbkdf2_hmac`, a key derivation, but no message authentication code. The project owner asked for the next batch of modules, `hmac` among them.

`hmac` has no `__all__`. Its public names are three functions, `new`, `digest` and `compare_digest`, the class `HMAC`, which a program may build directly, and three constants: `trans_36` and `trans_5C`, the two translation tables, and `digest_size`, which is `None`. An `HMAC` answers `update`, `digest`, `hexdigest` and `copy`, and carries `name`, `digest_size`, `block_size` and the legacy `blocksize`.

`digestmod` names the digest three ways in Python: a name `hashlib.new` takes, a `hashlib` constructor, or a module or callable answering a hash object. `hmac` drives the hash itself, feeding it Python's bytes and reading Python's digest back. A key is a `bytes` or a `bytearray`; a `memoryview` key is refused.

## Decision

`Hmac` is injected into every program beside the other mirrored modules. It has no instances.

Every public name of Python 3.15's `hmac` is on `Hmac`, with Python's parameters: `new`, `digest` and `compare_digest` as messages, and `HMAC`, `trans_36`, `trans_5C` and `digest_size` as attributes. The two tables are `bytes`, and `digest_size` is `none`.

`HMAC` is a POOP type named as Python's, built by `Hmac.new` or by `Hmac.HMAC` directly. It answers `update`, `digest`, `hexdigest` and `copy`, and its data attributes as read-only attributes, as `Hashlib`'s hashes do. `update` answers `none` (ADR 29).

The digest is a `str`, or one of `Hashlib`'s constructors: one of the twelve fixed ones, as `Hashlib.sha256`, or the classes `Hashlib.blake2b` and `Hashlib.blake2s`. Either is turned into the name `hashlib.new` takes before `hmac` sees it. A block of the program's own is refused, since what it answers is a POOP hash and `hmac` would drive it with Python's bytes. A missing digest is refused in POOP's words, as Python refuses it.

`compare_digest` answers a `bool`, for two ASCII `str`s or two bytes-like objects, as Python's does.

Refusals follow ADR 38, as `Hashlib`'s do: a wrong kind of argument in POOP's words (`#new's key must be a bytes or a bytearray, got a str`), and a wrong value in `hmac`'s sentence, raised as the mirror (`ValueError: unsupported hash algorithm nope`).

## Consequences

- `import hmac` is answered with `import is forbidden — hmac is already in scope as Hmac, as in Hmac.new(b"key", b"msg", "sha256")`.
- A program signs text by encoding it first, `Hmac.new(key, "poop".encode(), "sha256")`, as in Python.
- `Hmac.new(key, msg, lambda: Hashlib.sha256())` fails where Python would take a callable.
- The digests available depend on the OpenSSL that Python was built with, as `Hashlib`'s do; a SHAKE is refused, as in Python.
- A public name a later Python adds to `hmac`, or a method to `HMAC`, fails `tests/test_types/test_hmac.py` until POOP answers it.
