# Proposal

## Why

ADR 111 gave POOP the disk through `Path`, as Python has it. A program that
ports `glob.glob("**/*.py", recursive=True)` has to rewrite it as
`Path.rglob`, and `import glob` is refused (ADR 9).

The project owner asked for Python's `glob` module under the rules set for
`Math` (ADR 94): the module is an injected class, and a message lives on a
POOP type only when Python has a builtin or a method of that type behind it.
Python's `str` has no `glob`, so the functions live on `Glob` alone.

## What Changes

- **`Glob` is injected into every program**, beside the other injected
  classes, and has no instances: `Glob()` answers `Glob has no instances —
  send its functions to the class, as in Glob.glob("*.txt")`.
- **Every function of Python 3.15's `glob.__all__` is a message of `Glob`**,
  under its own name and with its own parameters: `glob`, `iglob`, `escape`
  and `translate`. `dir_fd` is left out: POOP cannot open a file descriptor.
- **`glob` and `iglob` read the disk as `Path` does**, with no sandbox (ADR
  111). `glob` answers a `list` of `str` (or `bytes`) names, `iglob` a
  one-shot iterator; `root_dir` takes a `str`, a `bytes` or a `Path`.
- **A wrong kind is refused in POOP's words** (`#glob's root_dir must be a
  str, a bytes or a path, got an int`); a `Path` as the pattern is refused
  rather than answered with CPython's `'PosixPath' object is not
  subscriptable`.
- **`import glob` is told where glob is**: `import is forbidden — glob is
  already in scope as Glob, as in Glob.glob("*.txt")`. Every other import's
  sentence lists `Glob`.
- **New ADR 132.**
- **Docs**: `README.md` (a *Glob* section), `MIGRATION.md` (the import row, a
  `glob` section and a `Glob` reference), `AGENTS.md` (the injected names and
  the disk).

## Capabilities

### New Capabilities
- `glob-type`: the injected `Glob` class and its functions.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Glob`, and `import glob` names
  `Glob`.

## Impact

- Code: `poop/types/glob_.py`, `poop/transformers/glob_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_glob.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`, `tests/test_iterator_protocol.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0132-*.md`.

## Out of scope

- **`dir_fd`.** POOP has no way to open a file descriptor.
- **A `Path` as the pattern.** Python's `glob` refuses one too.
