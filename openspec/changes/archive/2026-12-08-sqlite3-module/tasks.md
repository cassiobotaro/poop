# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Sqlite3 mirrors the sqlite3 module`.

## 1. Sqlite3

- [x] 1.1 Add `poop/types/sqlite3_.py` (design 1 to 5) and the namespace in `poop/transformers/sqlite3_.py`, wired into `_registry.py`. Verify: every scenario of `specs/sqlite3-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Sqlite3` in `no_import`'s sentence and answer `import sqlite3` with its own sentence. Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_sqlite3.py`, and update the sweeps. Verify: they pass.
- [x] 1.4 Write ADR 160. Add the *Sqlite3* section to `README.md`, the `sqlite3` section, the `Sqlite3` reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
