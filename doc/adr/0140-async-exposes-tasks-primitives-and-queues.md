# 140. Async exposes tasks, primitives and queues

Date: 2026-12-08

## Status

Accepted

Supersedes [77. Async runs coroutines, named after the keyword, not the module](0077-async-runs-coroutines-named-after-the-keyword-not-the-module.md)

Amended by [328. The thread and descriptor reasons no longer hold](0328-the-thread-and-descriptor-reasons-no-longer-hold.md)

Amended by [353. Async holds TaskGroup and to_thread](0353-async-holds-taskgroup-and-to-thread.md)

Amended by [354. Async holds asyncio's streams and servers](0354-async-holds-asyncio-s-streams-and-servers.md)

Amended by [355. Async holds asyncio's subprocesses](0355-async-holds-asyncio-s-subprocesses.md)

## Context

ADR 77 injected `Async` with four messages, `run`, `sleep`, `gather` and `timeout`, and exposed no tasks, no cancellation and no `TaskGroup`. Without tasks, a program cannot start a coroutine and leave it running, cannot wait for the first of several to finish, and has no lock, event or queue to coordinate coroutines with.

Since then, ADRs 94 to 114 mirrored whole modules under the owner's rules: a module's constants and classes are attributes, as in Python, and a POOP type answers a message only when Python's own type has the method. The project owner asked for `asyncio` to be weighed under those rules. Four scopes were put to the owner: leave `Async` as it is; add tasks, the synchronization primitives and the queues; add `TaskGroup` as well; or mirror all of `asyncio`. The owner chose the second.

`TaskGroup` raises an `ExceptionGroup`, which POOP does not mirror, and `except*` is refused (ADR 9). `to_thread`, `run_coroutine_threadsafe` and `wrap_future` run code on another thread, and the interpreter keeps no per-thread state. The streams, servers and subprocesses reach the network and other programs, and a stream is read with `async for`, which is refused. The event loop, its policies and the call graph hand out the loop and the frames of running coroutines, which ADR 76 keeps out of reach.

A block cannot await (ADR 75). A consumer that Python writes as `while True: item = await q.get()` is written as an async method that awaits and sends itself again. Ran with 5000 levels on CPython 3.15, such a recursion completes.

## Decision

`Async` keeps its name, its four messages and its lack of instances, and gains what `asyncio` offers for tasks, synchronization and queues, under `asyncio`'s names and parameters:

- Messages: `create_task(coro, *, name, eager_start)`, `current_task()`, `all_tasks()`, `wait_for(aw, timeout)`, `wait(fs, *, timeout, return_when)`, `shield(aw)` and `as_completed(fs, *, timeout)`.
- Classes, as attributes: `Future`, `Task`, `Lock`, `Event`, `Condition`, `Semaphore`, `BoundedSemaphore`, `Barrier`, `Queue`, `LifoQueue` and `PriorityQueue`.
- Constants, as attributes: `FIRST_COMPLETED`, `FIRST_EXCEPTION` and `ALL_COMPLETED`.
- Exceptions, as attributes: `CancelledError` and `TimeoutError`, the mirrors a program already reaches by name, and five new module mirrors, `InvalidStateError`, `QueueEmpty`, `QueueFull`, `QueueShutDown` and `BrokenBarrierError` under `RuntimeError`, as in CPython's tree.

Each class wraps CPython's and answers its public methods. A method that is a coroutine in Python answers a `Coroutine`, which builds CPython's coroutine only when awaited and carries its name, so a dropped `q.get()` warns `coroutine 'Queue.get' was never awaited`. Python's properties are read-only attributes: `barrier.parties`, `barrier.n_waiting`, `barrier.broken`, `queue.maxsize`. A lock, a condition, a semaphore and a barrier are entered with `AsyncWith`, as Python enters them with `async with`.

A `Future` and a `Task` leave out the methods that hand out the loop, the coroutine, its stack or a context: `get_loop`, `get_coro`, `get_stack`, `print_stack` and `get_context`. `exception()` answers the caught `Error`, as a `Try` handler receives it, and `set_exception` takes an `Error`, a mirror class or an instance of one. `add_done_callback` takes a block, which receives the `Future`. A native future is wrapped once while the program holds its wrapper, so `Async.current_task() == Async.current_task()` answers `True`.

`wait` and `as_completed` refuse a value that is not a task, a future or a coroutine in POOP's words; `wait` refuses a coroutine as CPython does, and names `Async.create_task`. A message that needs a running event loop (`create_task`, `current_task`, `all_tasks`, `shield`, `as_completed`) refuses outside one with `no running event loop — send #create_task inside an async method` and closes the coroutine it was handed.

We will expose no `TaskGroup`, no threads, no streams, servers or subprocesses, no event loop and no call graph. `timeout_at` is left out with them, since its deadline is read on the event loop's clock, as ADR 77's `Timeout` leaves out `when` and `reschedule`.

## Consequences

- `import asyncio` is answered with `import is forbidden — asyncio is already in scope as Async, as in Async.run(obj.main())`.
- `Async()` is answered with `Async has no instances — send its messages to the class, as in Async.run(obj.main())`.
- A program can leave a coroutine running and cancel it, so `CancelledError` now reaches a handler as the failure itself and not only as the cause of a timeout.
- `tests/test_types/test_async_tasks.py` fails when a later Python adds a name to `asyncio` that is neither mirrored nor listed as left out.
- A loop that awaits is still recursion. A later ADR may give a block a way to await, which would serve the queues first.
