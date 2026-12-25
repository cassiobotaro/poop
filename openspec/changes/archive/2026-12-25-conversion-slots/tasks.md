# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest -n auto` exits 0.

Each group is one commit, with its tests and its rows of `MIGRATION.md`. Tests that compare with Python go in `tests/test_python_parity.py`.

## 1. The slots

- [x] 1.1 Add the four slots to `_PROTOCOL_SLOTS` with their roles and the `bool` check of `__int__` (design 1). Verify: a test builds a class with each slot and reads a native answer and each refusal by role.

## 2. The converters

- [x] 2.1 Add the shared helper (design 2). Verify: tests cover a slot of the program, an inherited one, a builtin's own, and `__index__` behind it.
- [x] 2.2 Read the slots in `int` and `float`. Verify: the scenarios of their two requirements in `specs/protocol-slots/spec.md` are tests and pass.
- [x] 2.3 Read the slots in `complex`, `Decimal` and `Fraction` included, and in `bytes`. Verify: the scenarios of their two requirements are tests and pass.
- [x] 2.4 Read the slots in both `from_number`. Verify: the scenarios of `specs/float-type/spec.md` and `specs/complex-type/spec.md` pass.
- [x] 2.5 Time `int(3)`, `float(1)` and `bytes([1])` before and after. Verify: the numbers are in the pull request, and none is more than 5% slower.
- [x] 2.6 Write ADR 331, add `Amended by` to ADR 84, and add the four rows to the slot table of `MIGRATION.md`. Verify: every snippet prints what the doc shows.

## 3. The percent operator

- [x] 3.1 Answer the slots from the template field (design 3). Verify: the scenarios of the `%` requirement are tests and pass, and `"%d" % C()` keeps its refusal.

## 4. Math and Cmath

- [x] 4.1 Read the slots before the guards of `Math` and `Cmath`. Verify: the scenarios of their requirement are tests and pass.

## 5. Integration

- [x] 5.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 5.2 Run the gate and `openspec validate conversion-slots --strict`. Verify: both exit 0.

## Workflow follow-up

- Archive the change once it is implemented.
