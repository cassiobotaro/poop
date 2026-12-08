# Proposal

## Why

A POOP program that reads or writes a WAV file has no spelling for it, and
`import wave` is refused (ADR 9). The project owner asked for `wave` under the
rules set for `Math` (ADR 94) and `Bz2` (ADR 214): the module is an injected
class, its `open` takes a name, a `Path` or a `File` opened as bytes, and the
disk is reached with no sandbox (ADR 111).

## What Changes

- **`Wave` is injected into every program**, beside the other injected
  classes, and has no instances: `Wave()` answers `Wave has no instances —
  send its functions to the class, as in Wave.open("tone.wav")`.
- **What the module offers is reached through `Wave`**, under `wave`'s names
  and with its parameters, as ADR 264 lists: `open`, the reader and writer
  types `Wave_read` and `Wave_write`, `Error` and the format constants.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import wave` is told where wave is**: `import is forbidden — wave is
  already in scope as Wave, as in Wave.open("tone.wav")`. Every other import's
  sentence lists `Wave`.
- **New ADR 264.**
- **Docs**: `README.md` (a *Wave* section), `MIGRATION.md` (the import row,
  a `wave` section and a `Wave` reference), `AGENTS.md` (the injected names
  and the disk sentence).

## Capabilities

### New Capabilities
- `wave-type`: the injected `Wave` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Wave`, and `import wave` names
  `Wave`.

## Impact

- Code: `poop/types/wave_.py`, `poop/transformers/wave_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_wave.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0264-wave-is-an-injected-class-mirroring-the-wave-module.md`.

## Out of scope

- **`getfp` and `initfp`.** The first hands out the file a program already
  holds, and the second is how the constructor starts.
