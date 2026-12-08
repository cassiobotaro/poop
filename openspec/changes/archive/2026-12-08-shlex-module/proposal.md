# Proposal

## Why

A POOP program that reads a command line, a configuration line with quoted
values or the arguments of a script it writes for a shell has only
`str.split`, which breaks `'my file.txt'` in two, and `import shlex` is
refused (ADR 9).

The project owner asked for Python's `shlex` module under the rules set for
`Math` (ADR 94) and amended by ADR 115: the module is an injected class, what
is an attribute in Python is an attribute in POOP, and a message lives on a
POOP type only when Python has a method of that type behind it. Python's `str`
has no quote-aware `split` and no `quote`, so the functions live on `Shlex`
alone.

## What Changes

- **`Shlex` is injected into every program**, beside the other mirrored
  modules, and has no instances.
- **`split`, `quote` and `join` are messages of `Shlex`**, with `shlex`'s
  parameters. `split` answers a `list` of `str`s; `quote` and `join` a `str`.
- **`comments` and `posix` are `bool`s**: POOP has no truthiness.
- **The `shlex` lexer class is left out**: `split` is that lexer run to the
  end, and nothing in the module runs a command.
- **`import shlex` is told where shlex is**: `import is forbidden — shlex is
  already in scope as Shlex, as in Shlex.split("cp 'my file' dest")`. Every
  other import's sentence lists `Shlex`.
- **New ADR 151.**
- **Docs**: `README.md` (a *Shlex* section), `MIGRATION.md` (the import row,
  a `shlex` section and a `Shlex` reference), `AGENTS.md` (the injected
  names).

## Capabilities

### New Capabilities
- `shlex-type`: the injected `Shlex` class and its functions.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Shlex`, and `import shlex` names
  `Shlex`.

## Impact

- Code: `poop/types/shlex_.py`, `poop/transformers/shlex_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_shlex.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0151-*.md`.

## Out of scope

- **`shlex.shlex`**, the lexer read token by token and configured through its
  attributes, whose `source` directive opens files.
- **Messages on `str`.** `"a b".shell_split()` has no Python method behind it.
