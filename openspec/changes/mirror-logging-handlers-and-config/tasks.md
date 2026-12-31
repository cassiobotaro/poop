# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. Handlers

- [x] 1.1 Add `Logging.handlers` and ADR 359. Verify: `specs/logging-type/spec.md`'s scenarios about handlers hold.
- [x] 1.2 Pickle a `LogRecord`. Verify: `specs/pickle-type/spec.md`'s scenario holds.

## 2. Configuration

- [x] 2.1 Add `Logging.config` and ADR 360. Verify: `specs/logging-type/spec.md`'s scenarios about configurations hold.

## 3. Integration

- [x] 3.1 Run every snippet added to the docs, and the gate.
