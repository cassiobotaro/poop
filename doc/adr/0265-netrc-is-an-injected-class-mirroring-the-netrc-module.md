# 265. Netrc is an injected class mirroring the netrc module

Date: 2026-12-08

## Status

Accepted

## Context

A POOP program that logs in to an FTP, POP3, SMTP or IMAP server (ADRs 251 to 254) keeps the password in the program or reads it from a file it parses itself. The usual place for it is a `.netrc` file, and `import netrc` is refused (ADR 9).

The project owner asked for `netrc` under the rules set for `Math` (ADR 94). `netrc.__all__` holds the class `netrc`, which reads a file and holds the result in two plain attributes, `hosts` and `macros`, and the exception `NetrcParseError`. With no file named, `netrc` reads `~/.netrc`, and on POSIX refuses it when another user owns it or others may read it and it holds a password.

## Decision

`Netrc` is injected into every program beside the other injected classes. It has no instances. It is built as `Filecmp` is (ADR 231).

- `netrc(file=None)` answers a POOP type with the name Python gives it. `file` is a `str` or a `Path`; with none, `~/.netrc` is read with Python's ownership and permission check.
- `hosts` and `macros` are attributes (ADR 115), assignable as Python's are. `hosts` is a `dict` of machine names to `(login, account, password)` tuples and `macros` a `dict` of macro names to `list`s of lines. They are the program's own `dict`s: a change to one is seen by `authenticators` and by `print`.
- `authenticators(host)` answers the machine's tuple, the `default` entry's when the machine has none, or `None`.
- `print` writes the entries in a `.netrc` file's format, as Python's `repr` does.
- `NetrcParseError` is a module mirror under `Exception`, reached as `Netrc.NetrcParseError`. Its `msg`, `filename` and `lineno` are attributes, and its message is `netrc`'s own, naming the file and the line: `bad follower token 'oops' (creds, line 3)`.
- The disk is reached with no sandbox, as `Path` reaches it (ADR 111), and a missing file is `Path`'s `FileNotFoundError`.

Nothing of `netrc.__all__` is left out.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Netrc.netrc(5)` answers `#netrc expects a str or a path, got an int`, and `n.authenticators(5)` answers `#authenticators's host must be a str, got an int`.

## Consequences

- `import netrc` is answered with `import is forbidden — netrc is already in scope as Netrc, as in Netrc.netrc().authenticators("example.com")`. The general sentence lists `Netrc` among the injected names.
- A program's own class named `Netrc` is refused as a shadow of an injected name.
- `netrc` keeps Python's lower-case name, as `dircmp` does, since it is reached as `Netrc.netrc` and never injected on its own.
- A program can read the passwords in the user's `~/.netrc`, as a Python program can.
- `tests/test_types/test_netrc.py` holds `Netrc` to `netrc.__all__`: a name a later Python adds fails it until `Netrc` answers it.
