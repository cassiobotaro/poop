# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

- [x] 1.1 Add `Termios` and ADR 367. Verify: `specs/termios-type/spec.md`'s scenarios hold.
- [x] 1.2 Add `Tty` and ADR 368. Verify: `specs/tty-type/spec.md`'s scenarios hold.
- [x] 1.3 Run every snippet added to the docs, and the gate.
