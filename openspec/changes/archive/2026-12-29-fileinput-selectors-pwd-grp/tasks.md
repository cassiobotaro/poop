# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Each group is one commit, `feat(types): <Name> mirrors Python's <name> module`, with its ADR, its docs, its import sentence and its tests.

## 1. Fileinput

- [x] 1.1 Add `Fileinput` and ADR 351. Verify: `specs/fileinput-type/spec.md`'s scenarios hold.

## 2. Selectors

- [x] 2.1 Add `Selectors` and ADR 352. Verify: `specs/selectors-type/spec.md`'s scenarios hold.

## 3. Pwd and Grp

- [x] 3.1 Add `Pwd` and ADR 353. Verify: `specs/pwd-type/spec.md`'s scenarios hold.
- [x] 3.2 Add `Grp` and ADR 354. Verify: `specs/grp-type/spec.md`'s scenarios hold.

## 4. Integration

- [x] 4.1 Run every snippet added to the docs, and the gate.
