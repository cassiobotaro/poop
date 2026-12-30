# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. Enum

- [x] 1.1 Add the names to `Enum` and write ADR 357. Verify: the scenarios of `specs/enum-type/spec.md`.

## 2. Integration

- [x] 2.1 Run the gate, and `openspec validate mirror-enum-decorators --strict`. Verify: both exit 0.
