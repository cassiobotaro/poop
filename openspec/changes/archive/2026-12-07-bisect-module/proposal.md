# Proposal

## Why

A POOP program that keeps a sorted list, or maps a score to a grade by its
breakpoints, writes a binary search by hand, and `import bisect` is refused
(ADR 9).

The project owner asked for Python's `bisect` module under the rules set for
`Math` (ADR 94): the module is an injected class, its constants are
attributes, and a message lives on a POOP type only when Python has a builtin
or a method of that type behind it. Python's `list` has no `bisect`, so the
functions live on `Bisect` alone.

## What Changes

- **`Bisect` is injected into every program**, beside the other injected
  classes, and has no instances: `Bisect()` answers `Bisect has no instances —
  send its functions to the class, as in Bisect.bisect([1, 3, 5], 4)`.
- **Every function of Python 3.15's `bisect` is a message of `Bisect`**, under
  its own name and with its own parameters: `bisect_left`, `bisect_right`,
  `bisect`, `insort_left`, `insort_right` and `insort`, each with `lo`, `hi`
  and a keyword-only `key` block.
- **The `bisect` functions search a `list` or a `tuple`** and answer an `int`.
- **The `insort` functions change the program's own `list` in place** and
  answer `None`, as Python's do.
- **A wrong kind is refused in POOP's words** (`#bisect expects a list or a
  tuple, got a set`); a negative `lo` raises `bisect`'s own `ValueError`.
- **`import bisect` is told where bisect is**: `import is forbidden — bisect
  is already in scope as Bisect, as in Bisect.bisect([1, 3, 5], 4)`. Every
  other import's sentence lists `Bisect`.
- **New ADR 107.**
- **Docs**: `README.md` (a *Bisect* section), `MIGRATION.md` (the import row,
  a `bisect` section and a `Bisect` reference), `AGENTS.md` (the injected
  names).

## Capabilities

### New Capabilities
- `bisect-type`: the injected `Bisect` class and its functions.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Bisect`, and `import bisect`
  names `Bisect`.

## Impact

- Code: `poop/types/bisect_.py`, `poop/transformers/bisect_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_bisect.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0107-*.md`.

## Out of scope

- **Messages on `list` or `tuple`.** `xs.bisect(3)` has no Python method
  behind it.
- **Searching a `range`, a `str` or a `bytes`.** Python's `bisect` accepts any
  sequence; POOP's `list` and `tuple` are the ones a program keeps arbitrary
  elements in order in.
