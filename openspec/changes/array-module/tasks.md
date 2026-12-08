# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Array mirrors the array module`.

## 1. Array

- [x] 1.1 Add `poop/types/array_.py` (design 1 to 4) and the namespace in `poop/transformers/array_.py`, wired into `_registry.py`. Verify: every scenario of `specs/array-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Array` in `no_import`'s sentence and answer `import array` with its own sentence. Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_array.py`, and update `test_no_import.py`, `test_namespace.py`, `test_no_python_wording.py`, `test_iterator_protocol.py` and `test_python_attributes.py`. Verify: they pass.
- [x] 1.4 Write ADR 146. Add the *Array* section to `README.md`, the `array` section, the `Array` reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [ ] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [ ] 2.2 Run `openspec validate array-module --strict`. Verify: exit 0.
