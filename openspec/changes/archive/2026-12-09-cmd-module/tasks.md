# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Cmd builds a line-oriented shell from a program's class`.

## 1. Cmd

- [x] 1.1 Add `poop/types/cmd_.py` (design 1 to 3) and the namespace in `poop/transformers/cmd_.py`, wired into `_registry.py`. Verify: every scenario of `specs/cmd-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Cmd` in `no_import`'s sentence and answer `import cmd` with its own sentence. Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_cmd.py` (design 4), and update `test_no_import.py`, `test_namespace.py` and `test_no_python_wording.py`. Verify: they pass.
- [x] 1.4 Write ADR 280. Add the *Cmd* section to `README.md`, the `cmd` section, the `Cmd` reference and the import row to `MIGRATION.md`, and the name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
