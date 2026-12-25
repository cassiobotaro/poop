# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. Args and notes

- [x] 1.1 Copy a mirror's raw arguments and fields in `_error_fields.py`. Verify: `specs/configparser-type/spec.md`'s scenario.
- [x] 1.2 Answer `args` and `add_note` on a built exception and a caught error. Verify: the scenarios of `specs/exception-mirrors/spec.md` and `specs/error-type/spec.md`.
- [x] 1.3 Print the notes in the uncaught report, `Traceback` and `Logging`. Verify: `specs/traceback-type/spec.md`'s scenario.
- [x] 1.4 Give `CycleError` Python's two arguments. Verify: `specs/graphlib-type/spec.md`'s scenarios.
- [x] 1.5 Write ADR 328, amend ADRs 25, 63 and 134, and update `MIGRATION.md`. Verify: `tests/test_python_parity.py` passes.

## 2. Integration

- [x] 2.1 Run the gate.
- [x] 2.2 Run `openspec validate exception-args-and-notes --strict`. Verify: exit 0.
