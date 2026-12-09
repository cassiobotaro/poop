# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Warnings mirrors the warnings module`.

## 1. Warnings

- [x] 1.1 Mirror the `Warning` tree in `exceptions.py` and `mirrors.py` (design 1), and move `GetPassWarning` under `UserWarning`.
- [x] 1.2 Add `poop/types/warnings_.py` (design 2 to 5) and the namespace in `poop/transformers/warnings_.py`, wired into `_registry.py`. Verify: every scenario of `specs/warnings-type/spec.md` holds when run with `uv run poop`.
- [x] 1.3 Name `Warnings` in `no_import`'s sentence and answer `import warnings` with its own sentence (design 6). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.4 Add `tests/test_types/test_warnings.py`, and update `test_getpass.py`, `test_no_import.py`, `test_namespace.py` and `test_no_python_wording.py`. Verify: they pass.
- [x] 1.5 Write ADR 274 and mark ADRs 34 and 272 amended. Add the *Warnings* section to `README.md`, the `warnings` section, the `Warnings` reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.6 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [ ] 2.2 Run `openspec validate warnings-module --strict`. Verify: exit 0.
