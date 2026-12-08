# Proposal

## Why

A POOP program cannot queue calls to run at set times: `import sched` is
refused (ADR 9). The project owner asked for more modules.

## What Changes

- **`Sched` is injected into every program**, beside the other injected
  classes, and has no instances: `Sched()` answers `Sched has no instances —
  send its names to the class, as in Sched.scheduler()`.
- **`Sched.scheduler` and `Sched.Event`** mirror `sched.scheduler` and
  `sched.Event`, under their names and with their parameters, as ADR 263 lists.
  An action, a clock and a wait are blocks.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import sched` is told where sched is**: `import is forbidden — sched is
  already in scope as Sched, as in Sched.scheduler()`. Every other import's
  sentence lists `Sched`.
- **New ADR 263.**
- **Docs**: `README.md` (a *Sched* section), `MIGRATION.md` (the import row,
  a `sched` section and a `Sched` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `sched-type`: the injected `Sched` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Sched`, and `import sched` names
  `Sched`.

## Impact

- Code: `poop/types/sched_.py`, `poop/transformers/sched_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_sched.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0263-sched-is-an-injected-class-mirroring-the-sched-module.md`.

## Out of scope

- **Times that are not `int` or `float`.** Python accepts any values that
  compare; POOP refuses them up front.
