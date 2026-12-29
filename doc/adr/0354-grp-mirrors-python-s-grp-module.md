# 354. Grp mirrors Python's grp module

Date: 2026-12-29

## Status

Accepted

## Context

`Pwd` (ADR 353) answers a user's group as a number. Python's `grp` answers the group's name and its members. ADR 286 closed the list of mirrored modules, and a new one enters only when the project owner asks for it. The project owner asked for `grp`.

## Decision

`Grp` is an injected class mirroring `grp`, built as `Pwd` is, and `import grp` is refused in favour of it.

- `getgrnam`, `getgrgid` and `getgrall` are Python's. An entry is a `struct_group`, a tuple whose fields read by name.
- `gr_mem` is the `list` the entry holds, so it keeps what a program appends to it, as in Python (ADR 338).

## Consequences

Python has `grp` on Unix alone, as it has `pwd`.
