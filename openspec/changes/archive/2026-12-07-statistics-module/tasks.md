# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Statistics mirrors the statistics module`.

## 1. Statistics

- [x] 1.1 Add `poop/types/statistics_.py` and `poop/types/normal_dist.py` (design 1 to 5) and the namespace in `poop/transformers/statistics_.py`, wired into `_registry.py`. Verify: every scenario of `specs/statistics-type/spec.md` and `specs/normal-dist-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Statistics` in `no_import`'s sentence and answer `import statistics` with its own sentence (design 6). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_statistics.py` and `tests/test_types/test_normal_dist.py`, and update `test_no_import.py`, `test_namespace.py` and `test_no_python_wording.py`. Verify: they pass.
- [x] 1.4 Rename the class in `examples/idiomatic/statistics.py` and use `Statistics`. Verify: it runs.
- [x] 1.5 Write ADR 96. Add the *Statistics* section to `README.md`, the `statistics` section, the `Statistics` reference and the import row to `MIGRATION.md`, and the sixth name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.6 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 2.2 Run `openspec validate statistics-module --strict`. Verify: exit 0.
