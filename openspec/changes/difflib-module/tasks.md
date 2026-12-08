# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Difflib mirrors the difflib module`.

## 1. Difflib

- [x] 1.1 Add `poop/types/difflib_.py` (design 1 to 4) and the namespace in `poop/transformers/difflib_.py`, wired into `_registry.py`. Verify: every scenario of `specs/difflib-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Difflib` in `no_import`'s sentence and answer `import difflib` with its own sentence (design 5). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_difflib.py`, and update `test_no_import.py`, `test_namespace.py`, `test_no_python_wording.py`, `test_iterator_protocol.py` and `test_cloak.py`. Verify: they pass.
- [x] 1.4 Write ADR 123. Add the *Difflib* section to `README.md`, the `difflib` section, the `Difflib` reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [ ] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [ ] 2.2 Run `openspec validate difflib-module --strict`. Verify: exit 0.
