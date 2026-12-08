# Proposal

## Why

A POOP handler that catches an error can read its kind, message, cause and
context, but not where it happened: only the uncaught report (ADR 93) shows
the frames, and it stops the program. `import traceback` is refused (ADR 9).
The project owner approved the recommended scope for `traceback`: format a
caught error without handing out frames, reusing ADR 93's renderer.

## What Changes

- **`Traceback` is injected into every program**, beside the other injected
  classes, and has no instances: `Traceback()` answers `Traceback has no
  instances — send its functions to the class, as in Traceback.format_exc()`.
- **`format_exception`, `format_exc` and `print_exc`** format a caught error
  as the uncaught report prints it, with `limit` and `chain`, as ADR 273 lists.
- **The source a program ran is kept in its namespace**, under a reserved
  name, so a formatted frame quotes its line, in a file and in the REPL.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import traceback` is told where traceback is**: `import is forbidden —
  traceback is already in scope as Traceback, as in Traceback.format_exc()`.
  Every other import's sentence lists `Traceback`.
- **New ADR 273.**
- **Docs**: `README.md` (a *Traceback* section), `MIGRATION.md` (the import
  row, a `traceback` section and a `Traceback` reference), `AGENTS.md` (the
  injected names).

## Capabilities

### New Capabilities
- `traceback-type`: the injected `Traceback` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Traceback`, and `import traceback`
  names `Traceback`.

## Impact

- Code: `poop/types/traceback_.py`, `poop/types/_internal.py` (moved out of
  `logging_.py`), `poop/transformers/traceback_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`,
  `poop/executor.py`, `poop/interpreter.py`, `poop/report.py`.
- Tests: `tests/test_types/test_traceback.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`,
  `doc/adr/0273-traceback-is-an-injected-class-formatting-a-caught-error.md`.

## Out of scope

- **Frames and stacks**: `extract_tb`, `extract_stack`, `walk_tb`,
  `walk_stack`, `format_tb`, `format_stack`, `print_tb`, `print_stack`,
  `format_list`, `print_list`, `clear_frames`, `FrameSummary`, `StackSummary`
  and `TracebackException`.
- **`print_exception`, `format_exception_only` and `print_last`.**
