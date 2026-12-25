# Proposal

## Why

A handler cannot read what an exception was built from, nor add to it where the
error happened: `e.args` and `e.add_note()` are refused (ADR 63), though
neither reaches a frame or the interpreter. Python programs use both, and the
project owner asked for the refusal to be reviewed.

## What Changes

- **`args` is an attribute of a caught error and of a built exception**, a
  `Tuple` of POOP values, assignable as in Python.
- **`add_note(text)` attaches a line** that the uncaught report, `Traceback`
  and `Logging` print under the error's sentence.
- **`Graphlib.CycleError` carries Python's two arguments**, the sentence and
  the cycle.
- **A `getfloat`, `getint` or `getboolean` of a missing option raises
  `NoOptionError`**, where it failed with an `AttributeError` about `args`.
- **New ADR 328**, amending ADRs 25, 63 and 134.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `exception-mirrors`: a built exception answers `args` and `add_note`; only
  `with_traceback` is refused.
- `error-type`: a caught error answers both.
- `traceback-type`: a formatted error lists its notes.
- `graphlib-type`: a `CycleError`'s `args` holds the cycle.
- `configparser-type`: a number read from a missing option names the option.

## Impact

- Code: `poop/types/exceptions.py`, `error.py`, `_error_fields.py`,
  `traceback_.py`, `logging_.py`, `graphlib_.py`, `poop/executor.py`.
- Tests: `test_error.py`, `test_exceptions.py`, `test_graphlib.py`,
  `test_configparser.py`, `test_logging.py`, `test_python_parity.py`.
- Docs: `MIGRATION.md`, ADR 328.

## Out of scope

- **`with_traceback`**: a program is handed no traceback object (ADR 190).
- **A message that lists the notes**: Python's `__notes__` is a dunder, and no
  other name exists for it.
- **Python's arguments for the errors POOP words itself**, such as a
  `KeyError`'s key: every raise would have to carry them beside its sentence.
