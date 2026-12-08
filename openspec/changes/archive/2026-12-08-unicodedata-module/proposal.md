# Proposal

## Why

A POOP program that compares accented text, names a character or asks for
its category has no way to read the Unicode database, and `import
unicodedata` is refused (ADR 9).

The project owner asked for Python's `unicodedata` module under the rules set
for `Math` (ADR 94): the module is an injected class, its constants are
attributes, and a message lives on a POOP type only when Python has a builtin
or a method of that type behind it. Python's `str` has no `normalize` or
`category`, so the functions live on `Unicodedata` alone. What is an
attribute in Python is an attribute in POOP (ADR 115), so a `UCD`'s
`unidata_version` and a `Segment`'s `start` and `end` are attributes.

## What Changes

- **`Unicodedata` is injected into every program**, beside the other
  injected classes, and has no instances.
- **Every public function of Python 3.15's `unicodedata` is a message of
  `Unicodedata`**, under its own name and with its own parameters, the 3.15
  additions included: `block`, `extended_pictographic`,
  `grapheme_cluster_break`, `indic_conjunct_break`, `isxidstart`,
  `isxidcontinue` and `iter_graphemes`.
- **`Unicodedata.name` answers two messages**: with no argument it answers
  `Unicodedata`, as every class's `name()` does; with a character it is
  `unicodedata.name`.
- **`unidata_version`, `ucd_3_2_0` and `UCD` are attributes.** `UCD` is the
  type of `ucd_3_2_0`, which answers the database functions for Unicode 3.2.0
  and has `unidata_version` as an attribute.
- **`iter_graphemes` answers a `GraphemeBreakIterator` of `Segment`s**, each
  with `start` and `end` as attributes and printing as the cluster's text.
- **A wrong kind is refused in POOP's words**; a wrong value raises
  `unicodedata`'s own exception and sentence.
- **`import unicodedata` is told where unicodedata is.** Every other import's
  sentence lists `Unicodedata`.
- **New ADR 122.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `unicodedata-type`: the injected `Unicodedata` class, `UCD`, `Segment` and
  the grapheme iterator.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Unicodedata`, and `import
  unicodedata` names `Unicodedata`.

## Impact

- Code: `poop/types/unicodedata_.py`, `poop/transformers/unicodedata_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_unicodedata.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`, `tests/test_iterator_protocol.py`,
  `tests/test_cloak.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0122-*.md`.

## Out of scope

- **Messages on `str`.** `"é".normalize("NFD")` has no Python method behind
  it.
