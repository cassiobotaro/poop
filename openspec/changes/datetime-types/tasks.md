# Tasks

## 1. datetime

- [x] 1.1 Add `poop/types/datetime_.py` with the five types (design 1–6), `poop/transformers/datetime_.py` with their `NAMESPACE`, added to `_BINDING_SOURCES`, and their bridge entries. Teach `no_import` the `datetime` sentence and list the five names in the general one. Test every scenario of the `datetime-types` and `no-import-validator` specs, and that each type answers every name of its Python twin but the ones left out. Write ADR 101 with the `adr` skill. Update `AGENTS.md`, `README.md` (a *Dates and times* section) and `MIGRATION.md` (the import row and a `datetime` section); run every snippet added. Verify: `uv run pytest tests/test_types/test_datetime.py tests/test_validators/test_no_import.py tests/test_transformers/test_namespace.py tests/test_no_python_wording.py` exits 0.

## 2. Example

- [x] 2.1 Add `examples/idiomatic/calendar.py`, with fixed dates so its output is fixed, and its Smalltalk equivalent in the docstring (`Date newDay:month:year:`, `Duration days:`). List it in `examples/README.md` and raise the count. Verify: `uv run poop examples/idiomatic/calendar.py` runs and `uv run pytest tests/test_doc_counts.py tests/test_examples*.py` exits 0.

## 3. Integration

- [ ] 3.1 Run the full gate: `uv run pytest` (95% floor, summary line read), `uv run ruff check`, `uv run ruff format --check`, `uv run ty check poop/ tests/`, and every example. Verify: each command exits 0.
