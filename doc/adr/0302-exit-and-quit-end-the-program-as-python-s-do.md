# 302. Exit and quit end the program as Python's do

Date: 2026-12-12

## Status

Accepted

Amends [9. A validator is activated only with its substitute, except definitive bans](0009-a-validator-is-activated-only-with-its-substitute-except-definitive-bans.md)

Amends [34. Only the exceptions POOP can reach are mirrored](0034-only-the-exceptions-poop-can-reach-are-mirrored.md)

Amends [40. Programs are confined to a builtins allow-list](0040-programs-are-confined-to-a-builtins-allow-list.md)

Amends [182. Argparse is an injected class mirroring the argparse module](0182-argparse-is-an-injected-class-mirroring-the-argparse-module.md)

## Context

ADR 9 listed `exit`/`quit` among the definitive bans, and the `no_exit` validator refused any reference to either name with `exit() is forbidden — POOP offers no substitute`. A program could not end itself with a status, though a shell script tests that status, and the REPL needed a hint to say that Ctrl+D leaves it.

ADR 182 weighed mirroring `SystemExit` for `Argparse` and turned it down, since it would hand every program an `exit`, which ADR 40 kept out. `Argparse` ends the program by raising Python's `SystemExit` all the same; unmirrored, a program could not name it, and `kind()` on one answered `Exception`, a class it does not derive from.

POOP is Python with stronger object orientation. Its one legitimate limit is introspection and the interpreter's internals. Ending the program is neither: `exit(3)` raises `SystemExit(3)`, which any `try` can catch, and the interpreter turns an uncaught one into the process's status. Refusing it was a premise POOP added.

## Decision

The `no_exit` validator is removed. `exit` and `quit` are in the builtins allow-list (ADR 40), as the builtins Python's `site` adds, so a program rebinds them as a Python program can.

Each is a `Quitter`, a POOP object. Called with an optional code, it closes standard input, as Python's does, and raises `SystemExit` with the code as its native: `exit()` is `SystemExit(None)`, `exit(3)` is `SystemExit(3)`. A wrong count is refused in Python's sentence under the quitter's name: `exit() takes from 0 to 1 positional arguments but 2 were given`. Printed, `exit` says `Use exit() or Ctrl-D (i.e. EOF) to exit`, as Python's does.

`SystemExit` is mirrored as a third root, outside `Exception` as in CPython, beside `Exception` and `CancelledError` (ADR 81). `except_(SystemExit, h)` catches it, `e.code` reads the code as a POOP value, and `except_(Exception, h)` lets it through. `SystemExit.raise_(4)` raises it as any mirror is raised.

An uncaught `SystemExit` leaves the program as it is, so the process ends as a Python one does: an `int` code is the status, `None` is 0, and anything else is printed to standard error with status 1. The executor hands the code on as its native, so `SystemExit.raise_(4)`, whose code is a POOP `Int`, ends with status 4. At the REPL, `exit()` ends the session.

## Consequences

- POOP runs one validator fewer. MIGRATION's table of refused constructs loses its two rows, and `exit` leaves its list of what has no recipe.
- The REPL no longer rewords a refusal of `exit` with `Ctrl+D leaves the REPL`; `exit()` leaves it.
- `Argparse`'s usage error and `--help` raise the mirrored `SystemExit`, which `except_(SystemExit, h)` catches, as `except SystemExit` does in Python. Uncaught, they end the program with status 2 and 0, as before.
- A program reaching `SystemExit` through a mirror's table, `poop_class_of` among them, answers `SystemExit`, not `Exception`.
- `ArgumentParser.exit` is still left out by ADR 182; with `exit` in the language, it is a later change.
