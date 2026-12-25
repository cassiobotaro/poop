# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Each group is one commit, with its tests, its ADR and its docs.

## 1. Bisect

- [x] 1.1 Search any sequence, and insert into any that answers `insert` (ADR 321). Verify: `specs/bisect-type/spec.md`'s scenarios.

## 2. Logging

- [x] 2.1 Add `Logging.LoggerAdapter` (ADR 322). Verify: `specs/logging-type/spec.md`'s scenarios.

## 3. Argparse

- [ ] 3.1 Add `Argparse.Action`, taken by `add_argument` (ADR 323). Verify: `specs/argparse-type/spec.md`'s scenarios.

## 4. Unittest

- [ ] 4.1 Add `TestCase.subTest` (ADR 324). Verify: `specs/unittest-type/spec.md`'s scenarios.

## 5. Integration

- [ ] 5.1 Run every snippet added to `MIGRATION.md` and `doc/stdlib.md`. Verify: each prints what the doc shows.
- [ ] 5.2 Run the gate, and `openspec validate fill-module-gaps --strict`. Verify: both exit 0.
