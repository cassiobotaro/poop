# 290. What was left out for want of files, warnings or the machine is mirrored

Date: 2026-12-09

## Status

Accepted

Amends [108. Uuid is an injected class mirroring the uuid module](0108-uuid-is-an-injected-class-mirroring-the-uuid-module.md)

Amends [109. Hashlib is an injected class mirroring the hashlib module](0109-hashlib-is-an-injected-class-mirroring-the-hashlib-module.md)

Amends [110. Base64 is an injected class mirroring the base64 module](0110-base64-is-an-injected-class-mirroring-the-base64-module.md)

Amends [147. ZoneInfo is the zoneinfo type and carries the zoneinfo module](0147-zoneinfo-is-the-zoneinfo-type-and-carries-the-zoneinfo-module.md)

## Context

Four early mirrors left names out for reasons that later decisions removed:

- `base64.encode` and `base64.decode` (ADR 110) and `hashlib.file_digest` (ADR 109) were left out because they read and write file objects and POOP had no file I/O. `Path` reaches the disk (ADR 111), and `Io.BytesIO` keeps a file in memory (ADR 230).
- `uuid.uuid1`, `uuid.uuid6` and `uuid.getnode` (ADR 108) were left out because they read the host's hardware address and a POOP program did not reach the machine it runs on. `Platform`, `Os` and `Subprocess` reach it now (ADRs 269, 277 and 278). `SafeUUID` and `UUID.is_safe` went with `uuid1`.
- `zoneinfo.InvalidTZPathWarning` (ADR 147) was left out because POOP had no warnings. `Warnings` mirrors them (ADR 274).

## Decision

The four come in, under the rules of the ADR that left each out:

- `Base64.encode(input, output)` and `Base64.decode(input, output)` read one `File` opened as bytes and write another, and answer `None`. A malformed input raises the `ValueError` `b64decode` raises.
- `Hashlib.file_digest(fileobj, digest, /)` reads a `File` opened as bytes and answers the hash object, `HASH`, `blake2b` or `blake2s`. `digest` is a name or one of `Hashlib`'s constructors, as `Hmac`'s `digestmod` is (ADR 260); a block of the program's own is refused.
- `Uuid.uuid1(node=None, clock_seq=None)`, `Uuid.uuid6(node=None, clock_seq=None)` and `Uuid.getnode()` answer as Python's do. `Uuid.SafeUUID` is an enum of `safe`, `unsafe` and `unknown`, and `UUID.is_safe` answers one of its members.
- `ZoneInfo.InvalidTZPathWarning` is a mirror under `RuntimeWarning`, which `Warnings` filters and records as any other category.

A wrong kind is refused in POOP's words (ADR 38, ADR 289). The disk and the machine are reached with no sandbox, as `Path` and `Platform` reach them.

## Consequences

- `tests/test_types/test_base64.py`, `test_hashlib.py` and `test_uuid.py` hold the three classes to their modules with no name left out but the command line's.
- `MIGRATION.md` drops the four sentences that said these names had no POOP form.
