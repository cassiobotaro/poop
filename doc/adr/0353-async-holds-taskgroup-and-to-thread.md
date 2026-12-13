# 353. Async holds TaskGroup and to_thread

Date: 2026-12-13

## Status

Accepted

Amends [140. Async exposes tasks, primitives and queues](0140-async-exposes-tasks-primitives-and-queues.md)

## Context

ADR 140 left `TaskGroup` out of `Async` because it raises an `ExceptionGroup`, which POOP did not mirror, and `except*` was refused; it left `to_thread` out because the interpreter kept no per-thread state. ADR 328 found that the thread reason no longer holds, and ADR 349 mirrors exception groups and lets `Try` catch parts of one.

## Decision

- `Async.TaskGroup()` builds a `TaskGroup`, entered with `AsyncWith`, which hands the body the group. `tg.create_task(coroutine, *, name=None, eager_start=None)` starts a task in it and answers the `Task`, with `Async.create_task`'s refusals. Leaving waits for every task; a failure cancels the others, and the failures, the body's included, are raised together as an `ExceptionGroup`.
- `Async.to_thread(block, *args, **kwargs)` answers a coroutine that runs the block on a thread and answers what it answered, or raises what it raised.
- The event loop, `timeout_at` and the loop's clock stay hidden under ADR 140.

## Consequences

- Structured concurrency carries over from Python: `async with TaskGroup() as tg` and `except* ValueError` have POOP spellings.
- A blocking call can run beside the event loop without freezing it.
