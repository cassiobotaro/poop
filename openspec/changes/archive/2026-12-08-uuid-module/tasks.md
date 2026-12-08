# Tasks

## 1. Uuid

- [x] 1.1 Add `poop/types/uuid_.py` with `Uuid` and `UUID` (design, decisions 1–3) and `poop/transformers/uuid_.py` with its `NAMESPACE`, added to `_BINDING_SOURCES`. Teach `int` to convert a `UUID`. Teach `no_import` the `uuid` sentence and list `Uuid` in the general one. Test every scenario of the `uuid-type` and `no-import-validator` specs, that `Uuid` answers exactly `dir(uuid)` but the names left out, and that `UUID` answers every attribute of Python's but `is_safe`. Write ADR 108. Update `AGENTS.md`, `README.md` and `MIGRATION.md`; run every snippet added. Verify: `uv run pytest tests/test_types/test_uuid.py tests/test_validators/test_no_import.py tests/test_transformers/test_namespace.py tests/test_no_python_wording.py` exits 0.

## 2. Integration

- [x] 2.1 Run the full gate: `uv run pytest` (95% floor), `uv run ruff check`, `uv run ruff format --check`, `uv run ty check poop/ tests/`. Verify: each command exits 0.
