# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Argparse mirrors the argparse module`.
Group 2 is one commit, `feat(cli): the words after the program are its arguments`.

## 1. Argparse

- [x] 1.1 Add `poop/types/argparse_.py` (design 2 to 4) and the namespace in `poop/transformers/argparse_.py`, wired into `_registry.py`. Verify: `specs/argparse-type/spec.md`'s scenarios.
- [x] 1.2 Name `Argparse` in `no_import`'s sentence and answer `import argparse` with its own sentence. Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_argparse.py`, and update the structural tests. Verify: they pass.
- [x] 1.4 Write ADR 182 and the docs. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit.

## 2. The program's arguments

- [x] 2.1 Take the trailing words in `poop/cli.py` and set `sys.argv` for the run (design 1), with tests in `tests/test_cli.py`. Verify: `specs/cli/spec.md`'s scenarios.

## 3. Integration

- [x] 3.1 Run every program in `examples/`. Verify: each exits as before.
