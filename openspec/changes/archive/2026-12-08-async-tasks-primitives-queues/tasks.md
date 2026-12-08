# Tasks

## 1. Async

- [x] 1.1 Add `Future`, `Task`, the primitives and the queues as attributes of `Async`, the messages `create_task`, `current_task`, `all_tasks`, `wait_for`, `wait`, `shield` and `as_completed`, the three constants and the exception mirrors (design 1–4). Teach `no_import` the `asyncio` sentence. Test every scenario of the `async-type` and `no-import-validator` deltas. Write ADR 140, superseding ADR 77. Update `AGENTS.md`, `README.md` and `MIGRATION.md`; run every snippet added. Verify: `uv run pytest tests/test_types/test_async_tasks.py tests/test_types/test_async.py tests/test_validators/test_no_import.py tests/test_no_python_wording.py tests/test_iterator_protocol.py tests/test_cloak.py` exits 0.

## 2. Integration

- [x] 2.1 Run the full gate: `uv run pytest` (95% floor), `uv run ruff check`, `uv run ruff format --check`, `uv run ty check poop/ tests/`, and every example. Verify: each command exits 0.
