# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Csv mirrors the csv module`.

## 1. Csv

- [x] 1.1 Add `poop/types/csv_.py`, `poop/types/csv_dialect.py` and `poop/types/csv_rows.py` (design 1 to 3) and the namespace in `poop/transformers/csv_.py`, wired into `_registry.py`. Verify: every scenario of the three new specs holds when run with `uv run poop`.
- [x] 1.2 Name `Csv` in `no_import`'s sentence and answer `import csv` with its own sentence (design 4). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_csv.py`, and update `test_no_import.py`, `test_namespace.py`, `test_no_python_wording.py`, `test_iterator_protocol.py` and `test_cloak.py`. Verify: they pass.
- [x] 1.4 Write ADR 116. Add the *Csv* section to `README.md`, the `csv` section, the `Csv` reference and the import row to `MIGRATION.md`, and the twentieth name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 2.2 Check every spec scenario by hand, as the `openspec` CLI is not available here. Verify: each holds.
