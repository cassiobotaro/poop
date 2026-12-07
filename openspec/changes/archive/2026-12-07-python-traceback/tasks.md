# Tasks

Group 1 is one commit, `feat(cli): a run-time failure is reported as CPython's traceback`.
The executor, the error classes, the renderer and the REPL change together:
the renderer reads what the executor collects, and the old report cannot be
drawn from the new error, so a split commit would leave a tree that fails.

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. The traceback

- [x] 1.1 Add `Frame` and `Link` to `poop/errors.py` and `frames`, `links` and `filename` to `ExecutionError` (design decision 2). Split `chain_links` out of `describe_chain` in `poop/types/exceptions.py`. Verify: `uv run pytest tests/test_errors.py --no-cov` passes.
- [x] 1.2 Collect the program's frames and the links' frames in `poop/executor.py` (design decision 3). Verify: a failing program's `ExecutionError` carries one frame per send, outermost first.
- [x] 1.3 Render the traceback in `poop/report.py` (design decisions 4 and 5) and pass the REPL's inputs from `poop/repl.py`. Verify: each scenario of `specs/cli/spec.md` and `specs/repl/spec.md` holds when run by hand.
- [x] 1.4 Rewrite the tests that pinned the old run-time report in `tests/test_cli.py`, `tests/test_repl.py` and `tests/test_report.py`, and add one test per scenario. Verify: they pass.
- [x] 1.5 Write ADR 93, superseding ADR 65, and set ADR 65's status to `Superseded by` ADR 93. Verify: `git diff doc/adr/0065-*.md` touches its Status section only.
- [x] 1.6 Add the note to `MIGRATION.md`. Verify: its snippet prints what the note shows, with `uv run poop`.
- [x] 1.7 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits 0, as before.
- [x] 2.2 Run `openspec validate python-traceback --strict`. Verify: exit 0.

## Result

- 2.1: every example exits 0, as on `main`, except `examples/basics/greet.py` run with no input, which reads a line and fails with `EOFError` on both trees; given a name it prints its greeting.
