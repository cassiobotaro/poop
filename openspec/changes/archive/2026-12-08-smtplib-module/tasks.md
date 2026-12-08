# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Smtplib mirrors the smtplib module`.

## 1. Smtplib

- [x] 1.1 Add `poop/types/smtplib_.py` (design 1 and 2) and the namespace in `poop/transformers/smtplib_.py`, wired into `_registry.py`. Verify: every scenario of `specs/smtplib-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Smtplib` in `no_import`'s sentence and answer `import smtplib` with its own sentence (design 3). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_smtplib.py`, and update `test_no_import.py`, `test_namespace.py` and `test_no_python_wording.py`. Verify: they pass, against servers on the loopback address.
- [x] 1.4 Write ADR 252. Add the *Smtplib* section to `README.md`, the `smtplib` section, the `Smtplib` reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
