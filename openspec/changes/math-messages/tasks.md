# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Math mirrors the math module`. Group 2 is
one commit, `feat(types)!: the math functions leave Int and Float for Math`; it
depends on group 1, since the hint names a `Math` function that must exist.

## 1. Math

- [x] 1.1 Add `poop/types/math_.py` (design 1, 2 and 3) and its namespace in `poop/transformers/math_.py`, wired into `_registry.py`. Verify: every scenario of `specs/math-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Math` in `no_import`'s sentence and answer `import math` with the `Math` sentence (design 5). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_math.py` (one test per scenario, plus the table against `dir(math)`), and update `test_no_import.py`, `test_namespace.py` and `test_no_python_wording.py`'s unsampled set. Verify: they pass.
- [x] 1.4 Write ADR 94 and set ADR 67's status to `Superseded by` ADR 94. Verify: `git diff doc/adr/0067-*.md` touches its Status section only.
- [x] 1.5 Add the *Math* section to `README.md`, the `Math` section and the import row to `MIGRATION.md`, and the fifth name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.6 Run the gate and commit group 1.

## 2. The moved messages

- [x] 2.1 Delete the six from `Int`, the six from `Float` and the six delegations from `Boolean`. Verify: `(5).factorial()` is refused.
- [x] 2.2 Add the hint (design 4). Verify: `specs/does-not-understand/spec.md`'s scenarios.
- [x] 2.3 Move the tests of the twelve to `Math` and add the hint tests. Verify: they pass.
- [x] 2.4 Replace the three `MIGRATION.md` rows with a *moved to Math* note. Verify: no doc mentions `(n).factorial()` as a message.
- [x] 2.5 Run the gate and commit group 2.

## 3. Integration

- [x] 3.1 Run every program in `examples/`. Verify: each exits as on `main`.
- [x] 3.2 Run `openspec validate math-messages --strict`. Verify: exit 0.

## Result

- 3.1: every example exits 0, except `examples/basics/greet.py` run with no input, which reads a line and fails with `EOFError`, as on `main`.
