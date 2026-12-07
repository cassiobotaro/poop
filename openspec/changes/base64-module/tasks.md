# Tasks

## 1. Base64

- [x] 1.1 Add `poop/types/base64_.py` with `Base64` (design, decisions 1–3) and `poop/transformers/base64_.py` with its `NAMESPACE`, added to `_BINDING_SOURCES`. Teach `no_import` the `base64` sentence and list `Base64` in the general one. Test every scenario of the `base64-type` and `no-import-validator` specs, and that `Base64` answers exactly the names of `dir(base64)` but the ones left out. Write ADR 110. Update `AGENTS.md`, `README.md` (a *Base64* section) and `MIGRATION.md` (the import row and a `Base64` section); run every snippet added. Verify: `uv run pytest tests/test_types/test_base64.py tests/test_validators/test_no_import.py tests/test_transformers/test_namespace.py tests/test_no_python_wording.py` exits 0.

## 2. Integration

- [ ] 2.1 Run the full gate: `uv run pytest` (95% floor), `uv run ruff check`, `uv run ruff format --check`, `uv run ty check poop/ tests/`. Verify: each command exits 0.
