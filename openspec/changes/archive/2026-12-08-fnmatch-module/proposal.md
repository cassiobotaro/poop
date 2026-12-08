# Proposal

## Why

A POOP program that picks the `.py` names out of a list, or checks a name
against a shell-style pattern, writes the matching by hand or reaches for a
regular expression, and `import fnmatch` is refused (ADR 9).

The project owner asked for Python's `fnmatch` module under the rules set for
`Math` (ADR 94): the module is an injected class, and a message lives on a
POOP type only when Python has a builtin or a method of that type behind it.
Python's `str` has no `fnmatch`, so the functions live on `Fnmatch` alone.

## What Changes

- **`Fnmatch` is injected into every program**, beside the other injected
  classes, and has no instances: `Fnmatch()` answers `Fnmatch has no
  instances — send its functions to the class, as in Fnmatch.fnmatch("poop.py",
  "*.py")`.
- **Every function of Python 3.15's `fnmatch.__all__` is a message of
  `Fnmatch`**, under its own name and with its own parameters: `fnmatch`,
  `fnmatchcase`, `filter`, `filterfalse` and `translate`.
- **Answers are POOP values**: a `bool` from `fnmatch` and `fnmatchcase`, a
  `list` of the matching `str` or `bytes` names from `filter` and
  `filterfalse`, and a `str` from `translate`, which `Re` takes.
- **A wrong kind is refused in POOP's words** (`#fnmatch's name must be a str
  or a bytes, got an int`); a `str` name against a `bytes` pattern raises
  `fnmatch`'s own `TypeError`.
- **`import fnmatch` is told where fnmatch is**: `import is forbidden —
  fnmatch is already in scope as Fnmatch, as in Fnmatch.fnmatch("poop.py",
  "*.py")`. Every other import's sentence lists `Fnmatch`.
- **New ADR 131.**
- **Docs**: `README.md` (a *Fnmatch* section), `MIGRATION.md` (the import row,
  an `fnmatch` section and a `Fnmatch` reference), `AGENTS.md` (the injected
  names).

## Capabilities

### New Capabilities
- `fnmatch-type`: the injected `Fnmatch` class and its functions.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Fnmatch`, and `import fnmatch`
  names `Fnmatch`.

## Impact

- Code: `poop/types/fnmatch_.py`, `poop/transformers/fnmatch_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_fnmatch.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0131-*.md`.

## Out of scope

- **Messages on `str`.** `"a.py".fnmatch("*.py")` has no Python method behind
  it.
- **`glob`.** It reads the disk and is its own change.
