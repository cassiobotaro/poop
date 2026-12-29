# 353. Pwd mirrors Python's pwd module

Date: 2026-12-29

## Status

Accepted

## Context

`Os` answers a user's number, and nothing in POOP answers the name, the home directory or the shell behind it. Python's `pwd` reads them from the system's accounts. ADR 286 closed the list of mirrored modules, and a new one enters only when the project owner asks for it. The project owner asked for `pwd`.

## Decision

`Pwd` is an injected class mirroring `pwd`, and `import pwd` is refused in favour of it.

- `getpwnam`, `getpwuid` and `getpwall` are Python's, sent through the bridge `Os` uses, and a wrong kind is refused in POOP's words.
- An entry is a `struct_passwd`, a tuple whose fields read by name, built as `Os`'s results are.
- An account that is not there raises `KeyError` with Python's sentence.

## Consequences

Python has `pwd` on Unix alone. On Windows a program that names `Pwd` fails as it starts, as one that imports `pwd` does (ADR 325), and no other program is touched.
