# Proposal

## Why

A POOP program that writes source has to know whether a word is one of the
grammar's before it uses the word as a name, and `import keyword` is refused
(ADR 9). The project owner asked for `keyword` under the rules set for `Math`
(ADR 94).

## What Changes

- **`Keyword` is injected into every program**, beside the other injected
  classes, and has no instances: `Keyword()` answers `Keyword has no instances —
  send its functions to the class, as in Keyword.iskeyword("class")`.
- **What the module offers is reached through `Keyword`**, under `keyword`'s
  names: `iskeyword` and `issoftkeyword` as messages, `kwlist` and `softkwlist`
  as attributes, as ADR 270 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import keyword` is told where keyword is**: `import is forbidden — keyword
  is already in scope as Keyword, as in Keyword.iskeyword("class")`. Every other
  import's sentence lists `Keyword`.
- **New ADR 270.**
- **Docs**: `README.md` (a *Keyword* section), `MIGRATION.md` (the import row,
  a `keyword` section and a `Keyword` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `keyword-type`: the injected `Keyword` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Keyword`, and `import keyword`
  names `Keyword`.

## Impact

- Code: `poop/types/keyword_.py`, `poop/transformers/keyword_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_keyword.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0270-keyword-is-an-injected-class-mirroring-the-keyword-module.md`.

## Out of scope

- **Nothing of `keyword.__all__`.** Every name is mirrored.
