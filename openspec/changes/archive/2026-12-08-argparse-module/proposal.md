# Proposal

## Why

A POOP program cannot read its command line: `import argparse` and
`import sys` are refused (ADR 9), and `poop app.py a b` refuses the extra
words. The project owner asked for Python's `argparse` under the rules of
ADR 94 and ADR 115, with `ArgumentParser` and `Namespace` as POOP types and a
namespace's values as attributes, the program's own arguments reaching it
through the CLI, and nothing ending the interpreter abruptly unless it maps to
POOP's error handling.

## What Changes

- **The words after the program's file are the program's**: `poop app.py a
  b`, `poop -c code a b` and `poop - a b`, as with `python3`. `poop`'s own
  options are still read anywhere; `--` hands the rest to the program.
- **`Argparse` is injected into every program** and has no instances. Its
  classes, exceptions, formatters and constants are attributes.
- **A parser answers `argparse`'s methods**; `add_argument` answers an
  `Action`, `parse_args` a `Namespace` whose values are attributes.
- **A `type` is a block or a class**, sent the text.
- **A usage error and `--help` end the program** with status 2 and 0, as in
  Python; with `exit_on_error=False` a parse error is raised as
  `Argparse.ArgumentError`, which `Try` catches.
- **`import argparse` is told where argparse is.**
- **New ADR 182.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `argparse-type`: the injected `Argparse` class and its types.

### Modified Capabilities
- `cli`: the words after the program are its arguments; `-c` with a further
  word is no longer a usage error.
- `no-import-validator`: the sentence lists `Argparse`, and `import argparse`
  names `Argparse`.

## Impact

- Code: `poop/types/argparse_.py`, `poop/transformers/argparse_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`,
  `poop/cli.py`.
- Tests: `tests/test_types/test_argparse.py`, `tests/test_cli.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`, `tests/test_python_attributes.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0182-*.md`.

## Out of scope

- `ArgumentParser.exit`, which only ends the program.
- A program's own `Action` subclass, `register` and
  `convert_arg_line_to_args`.
- `FileType`, deprecated since Python 3.14.
- A `sys.argv` of POOP's own.
