# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Binascii mirrors the binascii module`.

## 1. Binascii

- [x] 1.1 Add `poop/types/binascii_.py` (design 1 and 2) and the namespace in `poop/transformers/binascii_.py`, wired into `_registry.py`. Verify: every scenario of `specs/binascii-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Binascii` in `no_import`'s sentence and answer `import binascii` with its own sentence (design 3). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_binascii.py`, and update `test_no_import.py`, `test_namespace.py` and `test_no_python_wording.py`. Verify: they pass.
- [x] 1.4 Write ADR 212. Add the *Binascii* section to `README.md`, the `binascii` section, the `Binascii` reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 2.2 Run `openspec validate binascii-module --strict`. Verify: exit 0.
