# Proposal

## Why

A `File` answered only what every file of Python's answers. The messages of
one kind of file, `Sys.stdout.buffer` and `peek` among them, were missing, and
ADR 286 makes that a bug. The project owner asked for the known gaps to be
filled.

## What Changes

- **A `File` answers** `buffer`, `raw`, `detach`, `peek`, `read1`,
  `readinto1`, `readall`, `closefd`, `errors`, `newlines`, `line_buffering`,
  `write_through` and `reconfigure`.
- **A detached file** raises `ValueError` as its mirror when asked if it is
  closed.
- **ADR 356** and `MIGRATION.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities
- `path-type`: what a file of each kind answers.
- `io-type`: what is under an `Io.TextIOWrapper`.

## Impact

- Code: `file.py` and `io_.py` in `poop/types/`.
- Tests: `tests/test_types/test_io.py`, and five programs run in both
  languages in `tests/test_python_parity.py`.

## Out of scope

- **`FileIO`, the buffered classes and the abstract bases of `io`** (ADR 159).
