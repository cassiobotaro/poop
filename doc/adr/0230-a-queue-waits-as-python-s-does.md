# 230. A queue waits as Python's does

Date: 2026-12-12

## Status

Accepted

Amends [201. Queue is an injected class whose queues never wait](0201-queue-is-an-injected-class-whose-queues-never-wait.md)

## Context

ADR 201 made `Queue`'s queues never wait. `get` on an empty queue raised `Queue.Empty` at once and `put` on a full one `Queue.Full`, whatever `block` and `timeout` said, and `join` with a task undone was refused with `#join would wait forever`. The reason was that POOP had no threads (ADR 128): nothing could put to a queue while a program waited on it, so a wait could only end with the answer it would give at once, or never.

On 2026-12-12 the project owner set a new rule: POOP behaves like Python, with stronger object-oriented elements, and the only legitimate restrictions are on introspection and the interpreter's internals, and asked for every restriction beyond those to be removed. ADR 227 brought threads in through `Threading`. A thread can now put to a queue while the program waits on it, take from a full one, and send the `task_done` that `join` waits for. ADR 201's premise no longer holds, and a queue that never waits breaks the program it exists for: a worker that sends `get()` to an empty queue gets `Empty` instead of its next job.

## Decision

A queue waits as Python's does. Only the part of ADR 201 about waiting changes; the class, its names, its exceptions and its POOP values stay as ADR 201 decided.

- `put(item, block=True, timeout=None)` and `get(block=True, timeout=None)` pass `block` and `timeout` to Python's queue. With `block` true, `get` on an empty queue waits until another thread puts, and `put` on a full one until another thread takes: for `timeout` seconds, then `Queue.Empty` or `Queue.Full`, or with no `timeout` for as long as it takes. With `block` false, or through `get_nowait` and `put_nowait`, they answer at once, as before.
- `join` waits until every item put has had its `task_done`. The `RuntimeError` `#join would wait forever` is removed.
- `SimpleQueue.get` waits in the same way. `SimpleQueue.put` never waits, as Python's never does, since the queue has no bound.
- `block` and `timeout` are still checked as ADR 201 checks them, a `bool` and a non-negative number or none. A `timeout` too long for the clock is `timeout is longer than Threading.TIMEOUT_MAX seconds`, as `Threading`'s locks word it (ADR 227).

## Consequences

- A program with no other thread that sends `get()` to an empty queue, or `join` with a task undone, waits forever, as Python's does. Ctrl-C stops it.
- The worker pattern of Python's documentation, threads that `get` jobs and send `task_done` while the program sends `join`, reads the same in POOP.
- A program written for ADR 201's queues that relied on an immediate `Empty` from `get()` now waits; `get(False)` or `get_nowait()` is the call that answers at once, in both languages.
- The wording sweep samples each queue holding more items than its sends take, so a `get(True)` it sends does not wait.
- `tests/test_types/test_queue.py` checks that `get` and `put` wait for another thread, that `join` waits for a worker's `task_done`, and that the calls that do not wait still raise at once.
