# Tasks

## 1. Json

- [x] 1.1 Add `poop/types/json_.py` with `Json` (design, decisions 1–5) and `poop/transformers/json_.py` with its `NAMESPACE`, added to `_BINDING_SOURCES`. Teach `no_import` the `json` sentence and list `Json` in the general one. Test every scenario of the `json-type` and `no-import-validator` specs, and that `Json` answers exactly the mirrored names of `json.__all__`. Write ADR 100 with the `adr` skill. Update `AGENTS.md`, `README.md` (a *Json* section) and `MIGRATION.md` (the import row and a `Json` section); run every snippet added. Verify: `uv run pytest tests/test_types/test_json.py tests/test_validators/test_no_import.py tests/test_transformers/test_namespace.py tests/test_no_python_wording.py` exits 0.

## 2. Example

- [x] 2.1 Add `examples/idiomatic/json_roundtrip.py`, with its Smalltalk equivalent in the docstring. List it in `examples/README.md` and raise the count. Verify: `uv run poop examples/idiomatic/json_roundtrip.py` runs and `uv run pytest tests/test_doc_counts.py tests/test_examples*.py` exits 0.

## 3. Integration

- [ ] 3.1 Run the full gate: `uv run pytest` (95% floor, summary line read), `uv run ruff check`, `uv run ruff format --check`, `uv run ty check poop/ tests/`, and every example. Verify: each command exits 0.
