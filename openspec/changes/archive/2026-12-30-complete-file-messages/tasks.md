# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. File

- [x] 1.1 Add the messages to `File` and write ADR 356. Verify: the scenarios of `specs/path-type/spec.md` and `specs/io-type/spec.md`.

## 2. Integration

- [x] 2.1 Run the gate, and `openspec validate complete-file-messages --strict`. Verify: both exit 0.
