# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. What depends on every module being loaded

- [x] 1.1 Find a mirror by its native's module; one `BlockingIOError`.
- [x] 1.2 Move the wait for threads out of `threading_`, register `Atexit`'s hook with the first handler, cloak each function where it is defined, load `logging_` with `async_` and `concurrent_futures`.

## 2. Loading by name

- [x] 2.1 Inject every name from `_injected.py` as a lazy import, load what a program names before it runs, and write ADR 325 with `tests/test_startup.py`.
- [x] 2.2 Build `CancelledError` apart from the other mirrors, and load `uuid` and `ipaddress` when `int` meets one.
- [x] 2.3 Load the REPL, the report and the highlighter when the CLI uses them.

## 3. Integration

- [x] 3.1 Run every example, recipe and documented program in a process of its own, before and after, and compare output and status.
- [x] 3.2 Run the gate and `openspec validate load-named-modules --strict`.
