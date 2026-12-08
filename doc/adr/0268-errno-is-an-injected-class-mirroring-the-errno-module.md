# 268. Errno is an injected class mirroring the errno module

Date: 2026-12-08

## Status

Accepted

## Context

A POOP program can name an error code only by its number, and `import errno` is refused (ADR 9). The project owner asked for `errno` under the rules set for `Math` (ADR 94).

`errno` has no `__all__`. Its public names are `errorcode`, a `dict` from each code to its name, and one `int` per code, and the codes differ from one system to the next: Linux and macOS share most of them, but not all, and not always with the same numbers.

A caught `OSError` refuses `errno`, `strerror` and `filename` as Python's attributes (ADR 33). Making them reachable is a separate decision, not taken here.

## Decision

`Errno` is injected into every program beside the other injected classes. It has no instances. It is built as `Math` is (ADR 94): every code is an `Int` attribute of the class, and `errorcode` a `Dict` from `Int` to `Str`, as `Http.client.responses` is (ADR 173).

The codes are read from the host's `errno` when the class is built, not spelled out, so a program sees the codes of the system it runs on, as a Python program does.

Nothing of `errno` is left out.

## Consequences

- `import errno` is answered with `import is forbidden — errno is already in scope as Errno, as in Errno.ENOENT`. The general sentence lists `Errno` among the injected names.
- A program's own class named `Errno` is refused as a shadow of an injected name.
- A code the host lacks is a name `Errno` does not understand, as it is a name `errno` lacks.
- Until a caught `OSError` answers its code, a program tells failures apart by catching the subclass, such as `FileNotFoundError`; `Errno` names a code and `errorcode` names a number.
- `tests/test_types/test_errno.py` holds `Errno` to `dir(errno)`: a code a later Python or another system adds fails it until `Errno` answers it.
