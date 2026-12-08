# Proposal

## Why

A POOP program that keeps its objects between runs has no spelling for it
but `Json`, which loses every class, and `import pickle` is refused (ADR 9).
The project owner asked for `pickle` under the rules set for `Math` (ADR 94),
and chose to hold `loads` to POOP's values and the program's own classes,
since Python's `pickle` runs whatever code the data names.

## What Changes

- **`Pickle` is injected into every program**, beside the other injected
  classes, and has no instances: `Pickle()` answers `Pickle has no instances —
  send its functions to the class, as in Pickle.dumps(xs)`.
- **What the module offers is reached through `Pickle`**, under `pickle`'s names
  and with its parameters, as ADR 239 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import pickle` is told where pickle is**: `import is forbidden — pickle is
  already in scope as Pickle, as in Pickle.dumps(xs)`. Every other import's sentence
  lists `Pickle`.
- **New ADR 239.**
- **Docs**: `README.md` (a *Pickle* section), `MIGRATION.md` (the import row,
  a `pickle` section and a `Pickle` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `pickle-type`: the injected `Pickle` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Pickle`, and `import pickle` names
  `Pickle`.

## Impact

- Code: `poop/types/pickle_.py`, `poop/transformers/pickle_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_pickle.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0239-pickle-is-an-injected-class-mirroring-part-of-the-pickle-module.md`.

## Out of scope

- **`PickleBuffer`, `buffer_callback` and `buffers`.** No POOP value hands out an out-of-band buffer.
- **The hooks a subclass of `Pickler` or `Unpickler` overrides.** `Pickler` and `Unpickler` are final POOP types, and `find_class` is where the restriction lives.
- **Loading any Python class but the natives POOP's values are written as.** Refused by the owner's decision, so loading runs no code the data names.
