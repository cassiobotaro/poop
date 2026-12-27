# 143. Argparse is an injected class mirroring the argparse module

Date: 2026-12-08

## Status

Accepted

Amended by [219. Exit and quit end the program as Python's do](0219-exit-and-quit-end-the-program-as-python-s-do.md)

Amended by [317. What a mirror's object sends itself reaches the override](0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md)

Amended by [323. A program's action is the one argparse runs](0323-a-program-s-action-is-the-one-argparse-runs.md)

Amended by [333. A field or an argument is the program's under any name](0333-a-field-or-an-argument-is-the-program-s-under-any-name.md)

Amended by [338. A list an object keeps is the one it answers](0338-a-list-an-object-keeps-is-the-one-it-answers.md)

## Context

A POOP program cannot read its command line. `import argparse` and `import sys` are refused (ADR 9), and `poop app.py a b` refused the extra words: typer answered `Got unexpected extra argument(s) (a b)`. A program that takes a file name or a flag has no way to be told one.

ADR 94 mirrored `math` as an injected class, ADR 96 put `statistics`'s classes on its mirror as attributes, and ADR 114 made what is an attribute in Python an attribute in POOP. The project owner asked for `argparse` under those rules, with `ArgumentParser` and `Namespace` as POOP types and a namespace's values as attributes, and asked that nothing end the interpreter abruptly unless it maps to POOP's error handling.

`argparse` ends the process on two occasions. On a usage error, `parse_args` prints the usage and the error to standard error and calls `sys.exit(2)`; on `--help` or `--version` it prints and calls `sys.exit(0)`. `exit_on_error=False` turns most parse errors into a raised `ArgumentError`, but not `--help`, which has no answer to give.

Three ways to treat that exit were weighed. Mirror `SystemExit`, so a program can catch it with `Try` and raise its own: this hands every program an `exit`, which ADR 40 keeps out, and a name for a construct POOP removed. Refuse to exit, raising `ArgumentError` for every usage error and `--help`: a POOP command line would then print a traceback for a missing argument and could not show its own help. Let `argparse` end the program as it ends a Python one: a usage error is reported as every command line reports one, and the program stops with the status a shell script tests.

## Decision

`Argparse` is injected into every program beside the other injected classes. It has no instances.

- `ArgumentParser`, `Namespace`, `ArgumentError`, `ArgumentTypeError`, `BooleanOptionalAction`, the five help formatters and the constants `SUPPRESS`, `OPTIONAL`, `ZERO_OR_MORE`, `ONE_OR_MORE`, `PARSER` and `REMAINDER` are attributes of the class. `BooleanOptionalAction` and the formatters are passed to a parser by name and have no instances.
- A parser answers `argparse`'s methods under their names and parameters: `add_argument`, `add_argument_group`, `add_mutually_exclusive_group`, `add_subparsers` (whose answer builds subcommands with `add_parser`), `set_defaults`, `get_default`, the four `parse_*` methods, `format_usage`, `format_help`, `print_usage`, `print_help` and `error`. `add_argument` answers an `Action` whose settings are read-only attributes.
- A namespace's values are attributes, read and assigned as in Python. What crosses into `argparse` (defaults, choices, constants) crosses as natives, so `argparse` compares and formats them as Python's would; what comes back crosses as POOP values.
- A `type` is any block or class a program can call: it is sent the argument as a `str` and its answer is the value. Its refusal, a `ValueError`, a `TypeError` or an `Argparse.ArgumentTypeError`, is worded by `argparse` as in Python.
- The words after the program's file are the program's: `poop app.py a b`, `poop -c code a b` and `poop - a b` hand `a b` to the program, as `python3` does, and `parse_args()` with no arguments reads them. The parser is named after the file, `-c` or `-`. `poop`'s own options are still read wherever they stand, as before; one a program also defines goes after `--` (`poop app.py -- --help`).
- A usage error, `error()`, `--help` and `--version` end the program as they end a Python one: `argparse` prints its text and the program stops with status 2 or 0. The stop unwinds the program, so a `Try`'s `finally_` runs, but no `except_` can catch it, since `SystemExit` has no name in POOP. With `exit_on_error=False`, a parse error is raised as `Argparse.ArgumentError` instead, which a program catches with `Try`.
- Left out: `exit`, which only ends the program as `exit()` would; `Action` subclasses, `register` and `convert_arg_line_to_args`, which take a program's own action class or hook, for a later change; and `FileType`, deprecated since Python 3.14, since a `Path` as the `type` does the same.

Refusals follow ADR 38: a wrong kind in POOP's words (`#add_argument's type must be a block or a class, got an int`), a wrong value in `argparse`'s sentence raised as the mirror (`argument --x: conflicting option string: --x`).

## Consequences

- `import argparse` is answered with `import is forbidden — argparse is already in scope as Argparse, as in Argparse.ArgumentParser(prog="app")`. The general sentence lists `Argparse`.
- `poop app.py extra` no longer refuses `extra`: it runs the program with it. `poop -c code file` runs the code with `file` as its argument instead of refusing the pair.
- A program can stop before its last line, through `argparse`, with status 2 or 0. Nothing else in POOP stops it that way.
- In the REPL, a usage error or `--help` ends the session, as it ends a Python REPL.
- The program's arguments are not reachable any other way: POOP has no `sys.argv`.
