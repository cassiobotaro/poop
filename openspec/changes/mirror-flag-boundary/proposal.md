# Proposal

## Why

`FlagBoundary` and `show_flag_values` of Python's `enum` had no name in POOP,
and a call that builds an enum refused `boundary`. ADR 286 makes that a bug,
and the project owner asked for the known gaps to be filled.

## What Changes

- **`Enum` answers** `FlagBoundary`, `STRICT`, `CONFORM`, `EJECT`, `KEEP` and
  `show_flag_values`.
- **A call that builds an enum** takes `boundary`.
- **ADR 358**, `MIGRATION.md` and `doc/stdlib.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities
- `enum-type`: the bits of a flag that no member names, and the bits of a value.

## Impact

- Code: `poop/types/enum_.py`.
- Tests: `tests/test_types/test_enum.py`, and one program run in both languages
  in `tests/test_python_parity.py`.

## Out of scope

- **The `boundary` class keyword** (ADR 19) and **`global_enum`** (ADR 358).
