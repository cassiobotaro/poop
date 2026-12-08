# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Contextvars mirrors the contextvars module`.

## 1. Contextvars

- [x] 1.1 Add `poop/types/contextvars_.py` (design 1, 2 and 3) and the namespace in `poop/transformers/contextvars_.py`, wired into `_registry.py`. Verify: every scenario of `specs/contextvars-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Contextvars` in `no_import`'s sentence and answer `import contextvars` with its own sentence (design 4). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_contextvars.py`, and update `test_no_import.py`, `test_namespace.py` and `test_no_python_wording.py`. Verify: they pass.
- [x] 1.4 Write ADR 271. Add the *Contextvars* section to `README.md`, the `contextvars` section, the `Contextvars` reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [ ] 2.2 Run `openspec validate contextvars-module --strict`. Verify: exit 0. (Not run: the CLI was not available in the session that wrote the change; the spec files follow the archived changes' format.)
