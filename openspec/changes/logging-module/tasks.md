# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Logging mirrors the logging module`.

## 1. Logging

- [ ] 1.1 Add `poop/types/logging_.py` (design 1 to 4) and the namespace in `poop/transformers/logging_.py`, wired into `_registry.py`. Verify: every scenario of `specs/logging-type/spec.md` holds when run with `uv run poop`.
- [ ] 1.2 Name `Logging` in `no_import`'s sentence and answer `import logging` with its own sentence (design 5). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [ ] 1.3 Add `tests/test_types/test_logging.py`, and update `test_no_import.py`, `test_namespace.py`, `test_no_python_wording.py` and `test_python_attributes.py`. Verify: they pass.
- [ ] 1.4 Write ADR 181. Add the *Logging* section to `README.md`, the `logging` section, the `Logging` reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [ ] 1.5 Run the gate and commit group 1.

## 2. Integration

- [ ] 2.1 Run every program in `examples/`. Verify: each exits as before.
