# Tasks

## 1. Hashlib

- [x] 1.1 Add `poop/types/hashlib_.py` with `Hashlib`, `HASH`, `HASHXOF`, `blake2b` and `blake2s` (design, decisions 1–4) and `poop/transformers/hashlib_.py` with its `NAMESPACE`, added to `_BINDING_SOURCES`. Teach `no_import` the `hashlib` sentence and list `Hashlib` in the general one. Test every scenario of the `hashlib-type` and `no-import-validator` specs, that `Hashlib` answers exactly `hashlib.__all__` but `file_digest`, and that each hash type answers every name of its Python twin. Write ADR 109. Update `AGENTS.md`, `README.md` and `MIGRATION.md`; run every snippet added. Verify: `uv run pytest tests/test_types/test_hashlib.py tests/test_validators/test_no_import.py tests/test_transformers/test_namespace.py tests/test_no_python_wording.py` exits 0.

## 2. Integration

- [ ] 2.1 Run the full gate: `uv run pytest` (95% floor), `uv run ruff check`, `uv run ruff format --check`, `uv run ty check poop/ tests/`. Verify: each command exits 0.
