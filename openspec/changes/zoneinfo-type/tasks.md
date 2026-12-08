# Tasks

## 1. zoneinfo

- [ ] 1.1 Add `poop/types/zoneinfo_.py` and the `_Zone` base in `poop/types/datetime_.py` (design 1–4), `poop/transformers/zoneinfo_.py` with its `NAMESPACE`, added to `_BINDING_SOURCES`, and the bridge entry. Teach `no_import` the `zoneinfo` sentence and list `ZoneInfo` in the general one. Test every scenario of the three delta specs. Write ADR 147. Update `AGENTS.md`, `README.md` and `MIGRATION.md`; run every snippet added. Verify: `uv run pytest tests/test_types/test_zoneinfo.py tests/test_types/test_datetime.py tests/test_validators/test_no_import.py tests/test_transformers/test_namespace.py tests/test_no_python_wording.py tests/test_python_attributes.py` exits 0.

## 2. Integration

- [ ] 2.1 Run the full gate: `uv run pytest` (95% floor), `uv run ruff check`, `uv run ruff format --check`, `uv run ty check poop/ tests/`. Verify: each command exits 0.
