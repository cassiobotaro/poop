# Proposal

## Why

A program that prepares a user name or a password under RFC 3454 reads the
RFC's tables one character at a time, and `import stringprep` is refused
(ADR 9). The project owner asked for the standard library modules that fit
POOP and were still left out, `stringprep` among them, under the rules set for
`Math` (ADR 94).

## What Changes

- **`Stringprep` is injected into every program**, beside the other injected
  classes, and has no instances: `Stringprep()` answers `Stringprep has no
  instances — send its functions to the class, as in Stringprep.in_table_c11(" ")`.
- **The eighteen table lookups are messages of `Stringprep`**, under
  `stringprep`'s names: each `in_table_*` answers a `bool`, each `map_table_*`
  a `str`.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import stringprep` is told where stringprep is.** Every other import's
  sentence lists `Stringprep`.
- **New ADR 281.**
- **Docs**: `README.md` (a *Stringprep* section), `MIGRATION.md` (the import
  row, a `stringprep` section and a `Stringprep` reference), `AGENTS.md` (the
  injected names).

## Capabilities

### New Capabilities
- `stringprep-type`: the injected `Stringprep` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Stringprep`, and `import
  stringprep` names `Stringprep`.

## Impact

- Code: `poop/types/stringprep_.py`, `poop/transformers/stringprep_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_stringprep.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, ADR 281.

## Out of scope

- **The sets the lookups read** (`b1_set`, `b3_exceptions`, `c22_specials`,
  `c6_set` to `c9_set`) and the `unicodedata` database the module imports.
