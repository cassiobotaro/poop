# Design

The decision, its alternatives and its consequences are ADR 284
(`doc/adr/0284-queue-is-an-injected-class-whose-queues-never-wait.md`). This file keeps what is specific to the change.

## 1. `Queue` is built like `Cmd`

`poop/types/queue_.py` holds a `@final` class `QueueModule(Object,
name="Queue")` with `__slots__ = ()`, a `__new__` that refuses, and the
module's seven names as class attributes. The namespace binds `Queue` to it.

## 2. The queues

`Queue`, `LifoQueue` and `PriorityQueue` wrap Python's, as `Async`'s queues do
(`poop/types/async_queue.py`), with the native class as `_native`.
`SimpleQueue` wraps `queue.SimpleQueue`. `put` and `get` check `block` and
`timeout` with `_no_wait`, then call Python's with `block=False`. `_taken`
raises the native `Empty`, `Full` and `ShutDown` as their mirrors. `join`
reads `unfinished_tasks` and refuses when it is not zero.
