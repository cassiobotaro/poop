# Proposal

## Why

A POOP program that suggests the word a user meant, shows what changed
between two versions of a text, or measures how alike two sequences are
writes the comparison by hand, and `import difflib` is refused (ADR 9).

The project owner asked for Python's `difflib` module under the rules set for
`Math` (ADR 94): the module is an injected class, its constants are
attributes, and a message lives on a POOP type only when Python has a builtin
or a method of that type behind it. Python's `str` and `list` have no `diff`,
so the functions live on `Difflib` alone. What is an attribute in Python is an
attribute in POOP (ADR 115), so a `SequenceMatcher`'s data, a `Differ`'s
filters and a `Match`'s fields are attributes.

## What Changes

- **`Difflib` is injected into every program**, beside the other injected
  classes, and has no instances.
- **Every name in Python 3.15's `difflib.__all__` is reached through
  `Difflib`**: `get_close_matches`, `ndiff`, `restore`, `context_diff`,
  `unified_diff`, `diff_bytes`, `IS_CHARACTER_JUNK` and `IS_LINE_JUNK` are
  messages; `SequenceMatcher`, `Differ`, `HtmlDiff` and `Match` are attributes.
- **A junk filter is a block.**
- **What Python answers as a generator is a one-shot iterator** named after
  the message (`<unified_diff>`).
- **`SequenceMatcher`** answers Python's methods; `a`, `b`, `isjunk`,
  `autojunk`, `b2j`, `bjunk`, `bpopular`, `fullbcount`, `matching_blocks` and
  `opcodes` are read-only attributes.
- **`Match` is a named `tuple`** whose `a`, `b` and `size` are attributes.
- **`Differ`'s `linejunk` and `charjunk`** are attributes a program reads and
  assigns. **`HtmlDiff`** answers `make_file` and `make_table`.
- **A wrong kind is refused in POOP's words**; a wrong value raises
  `difflib`'s own `ValueError`.
- **`import difflib` is told where difflib is.** Every other import's sentence
  lists `Difflib`.
- **New ADR 123.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `difflib-type`: the injected `Difflib` class, its functions and classes.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Difflib`, and `import difflib`
  names `Difflib`.

## Impact

- Code: `poop/types/difflib_.py`, `poop/transformers/difflib_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_difflib.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`, `tests/test_iterator_protocol.py`,
  `tests/test_cloak.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0123-*.md`.

## Out of scope

- **Messages on `str` or `list`.** `old.diff(new)` has no Python method
  behind it.
- **Writing the diff to a file.** A program prints it or keeps the lines.
