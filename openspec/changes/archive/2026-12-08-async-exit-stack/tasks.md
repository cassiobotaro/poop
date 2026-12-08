# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Contextlib.AsyncExitStack, entered with AsyncWith`.

## 1. AsyncExitStack

- [x] 1.1 Add `AsyncExitStack` to `poop/types/contextlib_.py` (design 1 and 2). Verify: every scenario of `specs/contextlib-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Update `tests/test_types/test_contextlib.py` and `tests/test_no_python_wording.py`. Verify: they pass.
- [x] 1.3 Write ADR 250. Extend the *Contextlib* section of `README.md` and the `Contextlib` reference of `MIGRATION.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.4 Run the gate and commit group 1.
