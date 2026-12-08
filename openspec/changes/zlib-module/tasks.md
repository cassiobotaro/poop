# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Zlib mirrors the zlib module`.

## 1. Zlib

- [x] 1.1 Add `poop/types/zlib_.py` (design 1 to 3) and the namespace in `poop/transformers/zlib_.py`, wired into `_registry.py`. Verify: every scenario of `specs/zlib-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Zlib` in `no_import`'s sentence and answer `import zlib` with its own sentence (design 4). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_zlib.py`, and update `test_no_import.py`, `test_namespace.py` and `test_no_python_wording.py`. Verify: they pass.
- [x] 1.4 Write ADR 125. Add the *Zlib* section to `README.md`, the `zlib` section, the `Zlib` reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 2.2 Run `openspec validate zlib-module --strict`. Verify: exit 0.
