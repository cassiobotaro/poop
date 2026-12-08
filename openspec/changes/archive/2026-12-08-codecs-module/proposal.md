# Proposal

## Why

A POOP program that decodes bytes arriving in pieces, or strips a
byte-order mark, has no spelling for it, and `import codecs` is refused
(ADR 9). The project owner asked for `codecs` under the rules set for `Math`
(ADR 94), held to the four text encodings and three error handlers every
other message takes (ADR 46).

## What Changes

- **`Codecs` is injected into every program**, beside the other injected
  classes, and has no instances: `Codecs()` answers `Codecs has no instances —
  send its functions to the class, as in Codecs.encode("olá", "utf-8")`.
- **What the module offers is reached through `Codecs`**, under `codecs`'s names
  and with its parameters, as ADR 238 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import codecs` is told where codecs is**: `import is forbidden — codecs is
  already in scope as Codecs, as in Codecs.encode("olá", "utf-8")`. Every other import's sentence
  lists `Codecs`.
- **New ADR 238.**
- **Docs**: `README.md` (a *Codecs* section), `MIGRATION.md` (the import row,
  a `codecs` section and a `Codecs` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `codecs-type`: the injected `Codecs` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Codecs`, and `import codecs` names
  `Codecs`.

## Impact

- Code: `poop/types/codecs_.py`, `poop/transformers/codecs_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_codecs.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0238-codecs-is-an-injected-class-mirroring-part-of-the-codecs-module.md`.

## Out of scope

- **`register` and `register_error`.** They add encodings and handlers past the four and three ADR 46 allows.
- **`open` and `EncodedFile`.** `Path.open` and `Io.TextIOWrapper` open and wrap a file with an encoding.
- **`CodecInfo`'s constructor, `Codec`, `IncrementalEncoder`, `IncrementalDecoder` and the four stream classes as bases, `getreader` and `getwriter`.** They are what a Python class builds on.
- **The six `*_errors` functions and `lookup_error`.** They take a `UnicodeError`, which POOP does not mirror.
