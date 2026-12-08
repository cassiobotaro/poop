# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(cli): the words after the program are its arguments`.
Group 2 is one commit, `feat(types): Argparse mirrors the argparse module`.

## 1. The program's arguments

- [ ] 1.1 Take the trailing words in `poop/cli.py` and set `sys.argv` for the run (design 1). Verify: `specs/cli/spec.md`'s scenarios.

## 2. Argparse

- [ ] 2.1 Add `poop/types/argparse_.py` (design 2 to 4) and the namespace in `poop/transformers/argparse_.py`, wired into `_registry.py`. Verify: `specs/argparse-type/spec.md`'s scenarios.
- [ ] 2.2 Name `Argparse` in `no_import`'s sentence and answer `import argparse` with its own sentence. Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [ ] 2.3 Add `tests/test_types/test_argparse.py` and the CLI tests, and update the structural tests. Verify: they pass.
- [ ] 2.4 Write ADR 182 and the docs. Verify: every snippet added prints what the doc shows.
- [ ] 2.5 Run the gate and commit.

## 3. Integration

- [ ] 3.1 Run every program in `examples/`. Verify: each exits as before.
