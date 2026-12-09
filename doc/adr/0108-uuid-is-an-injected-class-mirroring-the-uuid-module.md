# 108. Uuid is an injected class mirroring the uuid module

Date: 2026-12-07

## Status

Accepted

Amended by [290. What was left out for want of files, warnings or the machine is mirrored](0290-what-was-left-out-for-want-of-files-warnings-or-the-machine-is-mirrored.md)

## Context

A POOP program cannot make a UUID. `import uuid` is refused (ADR 9), and no POOP type answers one. ADRs 94 to 100, 109 and 110 mirror other modules and leave every further one to its own decision.

The project owner asked for `uuid`, built as the other modules are, under two rules. A module's constants are attributes, as in Python. A POOP type answers a message only if Python's own type has the equivalent builtin or method.

`uuid` answers `uuid.UUID` objects, whose fields are read-only attributes and which Python's `str()`, `int()`, `==`, `<` and `hash()` take. Its generators differ in what they need. `uuid4` is random, `uuid7` random and time-ordered, `uuid8` built from the program's own numbers, and `uuid3` and `uuid5` hashed from a namespace and a name. `uuid1` and `uuid6`, called without a `node`, read the host's network hardware address through `getnode`, which may run a system command to find it. `SafeUUID` and `UUID.is_safe` report whether `uuid1`'s platform call was multiprocess-safe; every other UUID is `unknown`.

A POOP program has no file I/O and no `os` (ADR 40): it does not reach the machine it runs on.

## Decision

`Uuid` is injected into every program beside the other mirrored modules. It has no instances.

`uuid3`, `uuid4`, `uuid5`, `uuid7` and `uuid8` are messages of `Uuid`, with Python's parameters. `uuid1`, `uuid6` and `getnode` are not mirrored, nor are `SafeUUID` and `UUID.is_safe`.

The constants are attributes: `NAMESPACE_DNS`, `NAMESPACE_URL`, `NAMESPACE_OID`, `NAMESPACE_X500`, `NIL` and `MAX` as `UUID`s, and `RESERVED_NCS`, `RFC_4122`, `RESERVED_MICROSOFT` and `RESERVED_FUTURE` as `str`s.

`Uuid.UUID` is a POOP type built from Python's `hex`, `bytes`, `bytes_le`, `fields`, `int` and `version`. Python's data attributes are read-only attributes in POOP too (`u.hex`, `u.version`, `u.bytes`), as the project owner ruled for every POOP type. A `UUID` prints as its canonical text, compares, orders and hashes by value, and converts with `str(u)` and `int(u)`, since Python's builtins convert one. POOP's `int` converter learns `UUID` for that.

Nothing is added to `Str`, `Bytes` or `Int`.

Refusals follow ADR 38: a wrong kind of argument in POOP's words (`#uuid5's namespace must be a UUID, got a str`), and a wrong value in `uuid`'s sentence, raised as the mirror (`ValueError: badly formed hexadecimal UUID string`).

## Consequences

- `import uuid` is answered with `import is forbidden — uuid is already in scope as Uuid, as in Uuid.uuid4()`.
- `Uuid.uuid1()` is not understood. A program that wants a time-ordered UUID sends `Uuid.uuid7()`, which RFC 9562 recommends over versions 1 and 6.
- A program cannot learn the host's hardware address through `Uuid`.
- `UUID` has no `is_safe` message.
- A name a later Python adds to `uuid`, or an attribute to `uuid.UUID`, fails `tests/test_types/test_uuid.py` until POOP answers it or the test lists it as left out.
