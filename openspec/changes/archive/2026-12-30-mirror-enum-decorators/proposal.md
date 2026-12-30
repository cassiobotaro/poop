# Proposal

## Why

`unique`, `verify`, `member` and `nonmember` of Python's `enum` had no name in
POOP, and ADR 286 makes that a bug. The project owner asked for the known gaps
to be filled.

## What Changes

- **`Enum` answers** `unique`, `verify`, `member`, `nonmember`, `EnumCheck`,
  `UNIQUE`, `CONTINUOUS` and `NAMED_FLAGS`. No enum that extends it does.
- **ADR 357**, `MIGRATION.md` and `doc/stdlib.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities
- `enum-type`: the checks of an enum, and what of a class body is a member.

## Impact

- Code: `poop/types/enum_.py`.
- Tests: `tests/test_types/test_enum.py`, and two programs run in both
  languages in `tests/test_python_parity.py`.

## Out of scope

- **`global_enum`, `show_flag_values` and `FlagBoundary`**, and the `boundary`
  class keyword (ADR 19).
