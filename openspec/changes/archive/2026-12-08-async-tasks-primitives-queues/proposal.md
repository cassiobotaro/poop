# Proposal

## Why

`Async` runs coroutines with four messages, `run`, `sleep`, `gather` and
`timeout`, and ADR 77 exposes no tasks, no cancellation and no queue. A
program cannot leave a coroutine running, wait for the first of several to
finish, or coordinate coroutines with a lock, an event or a queue. The project
owner weighed four scopes for `asyncio` (nothing more; tasks, primitives and
queues; that and `TaskGroup`; all of it) and chose tasks, primitives and
queues, under the rules set for the mirrored modules: a module's classes and
constants are attributes, and a type answers only Python's methods.

## What Changes

- **New messages on `Async`**: `create_task`, `current_task`, `all_tasks`,
  `wait_for`, `wait`, `shield` and `as_completed`, with `asyncio`'s parameters.
- **New classes as attributes of `Async`**: `Future`, `Task`, `Lock`, `Event`,
  `Condition`, `Semaphore`, `BoundedSemaphore`, `Barrier`, `Queue`,
  `LifoQueue` and `PriorityQueue`, each answering Python's methods. A method
  that is a coroutine in Python answers a `Coroutine`; Python's properties are
  read-only attributes. Locks, conditions, semaphores and barriers are entered
  with `AsyncWith`.
- **Constants as attributes**: `FIRST_COMPLETED`, `FIRST_EXCEPTION`,
  `ALL_COMPLETED`.
- **Exceptions as attributes**: `CancelledError`, `TimeoutError`, and the new
  module mirrors `InvalidStateError`, `QueueEmpty`, `QueueFull`,
  `QueueShutDown` and `BrokenBarrierError`.
- **`Async()`'s refusal** reads `Async has no instances — send its messages to
  the class, as in Async.run(obj.main())`.
- **`import asyncio`** is told where it is: `import is forbidden — asyncio is
  already in scope as Async, as in Async.run(obj.main())`.
- **New ADR 140**, superseding ADR 77.
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### Modified Capabilities
- `async-type`: the new messages, classes, constants and exceptions.
- `no-import-validator`: `import asyncio` names `Async`.

## Impact

- Code: `poop/types/async_.py`, `poop/types/async_future.py` (new),
  `poop/types/async_sync.py` (new), `poop/types/async_queue.py` (new),
  `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_async_tasks.py` (new),
  `tests/test_types/test_async.py`, `tests/test_validators/test_no_import.py`,
  `tests/test_no_python_wording.py`, `tests/test_iterator_protocol.py`,
  `tests/test_cloak.py`.
- No new injected name: everything is reached through `Async`.

## Out of scope

- **`TaskGroup`**: it raises an `ExceptionGroup`, which POOP does not mirror,
  and `except*` is refused.
- **Threads** (`to_thread`, `run_coroutine_threadsafe`, `wrap_future`): the
  interpreter keeps no per-thread state.
- **Streams, servers and subprocesses**: they reach the network and other
  programs, and a stream is read with `async for`, which is refused.
- **The event loop, its policies and the call graph**, and the `Future`
  methods that hand them out (`get_loop`, `get_coro`, `get_stack`,
  `print_stack`, `get_context`): they expose the loop and running frames.
- **`timeout_at`**: its deadline is on the loop's clock, which is not exposed.
- **A block that awaits**: a loop of awaits stays recursion over async methods.
