# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Glob mirrors the glob module`.

## 1. Glob

- [ ] 1.1 Add `poop/types/glob_.py` (design 1 to 4) and the namespace in `poop/transformers/glob_.py`, wired into `_registry.py`. Verify: every scenario of `specs/glob-type/spec.md` holds when run with `uv run poop`.
- [ ] 1.2 Name `Glob` in `no_import`'s sentence and answer `import glob` with its own sentence (design 5). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [ ] 1.3 Add `tests/test_types/test_glob.py`, and update `test_no_import.py`, `test_namespace.py`, `test_no_python_wording.py` and `test_iterator_protocol.py`. Verify: they pass.
- [ ] 1.4 Write ADR 132. Add the *Glob* section to `README.md`, the `glob` section, the `Glob` reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [ ] 1.5 Run the gate and commit group 1.

## 2. Integration

- [ ] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [ ] 2.2 Run `openspec validate glob-module --strict`. Verify: exit 0.
