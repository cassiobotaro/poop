# 272. Getpass is an injected class mirroring the getpass module

Date: 2026-12-08

## Status

Accepted

Amended by [274. Warnings is an injected class mirroring the warnings module](0274-warnings-is-an-injected-class-mirroring-the-warnings-module.md)

## Context

A POOP program that asks for a password or a token reads it with `"Password: ".input()` (ADR 9), which echoes every character typed. `import getpass` is refused (ADR 9), and with it the module that reads a line without echo and the one that answers the login name.

`getpass.__all__` holds `getpass`, `getuser` and `GetPassWarning`. `getpass(prompt="Password: ", stream=None, *, echo_char=None)` reads from the terminal and writes its prompt to `stream`, or to the terminal. Without a terminal it falls back to standard input, prints `Warning: Password input may be echoed.` to the stream, and also warns with a `GetPassWarning`, a `UserWarning` whose printed form names `getpass.py` and the line that warned. POOP mirrors no `Warning` class and has no `warnings` (the proposal for the batch leaves `warnings` to a decision of its own). `getuser()` reads `LOGNAME`, `USER`, `LNAME` and `USERNAME`, then the password database, and raises `OSError` when none answers.

## Decision

`Getpass` is injected into every program beside the other injected classes. It has no instances. It is built as `Quopri` is (ADR 232).

- `getpass(prompt="Password: ", stream=None, *, echo_char=None)` takes a `str` prompt, a `File` opened as text or none for `stream`, an `Io.StringIO` included (ADR 230), and a `str` or none for `echo_char`, and answers a `str`. The end of input raises `EOFError` with the sentence `"prompt".input()` raises.
- `getuser()` answers a `str`; with no user to name, it raises `OSError`.
- `GetPassWarning` is an attribute of `Getpass`, mirrored under `Exception`, since POOP has no `Warning` tree. `getpass` does not emit it: without a terminal the program's reader sees only the one printed line, not a second one naming Python's source.

Nothing of `getpass.__all__` is left out.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Getpass.getpass(5)` answers `#getpass's prompt must be a str, got an int`. A refusal of `getpass`'s own, such as an `echo_char` of two characters, keeps Python's sentence.

## Consequences

- `import getpass` is answered with `import is forbidden — getpass is already in scope as Getpass, as in Getpass.getuser()`. The general sentence lists `Getpass` among the injected names.
- A program's own class named `Getpass` is refused as a shadow of an injected name.
- A program reads the terminal through `Getpass.getpass` as it reads standard input through `input`; it gains no channel it did not have.
- `tests/test_types/test_getpass.py` holds `Getpass` to `getpass.__all__`, and reads through `getpass`'s fallback, since a test has no terminal.
