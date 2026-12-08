# Design

The decision, its alternatives and its consequences are ADR 140
(`doc/adr/0140-async-exposes-tasks-primitives-and-queues.md`). This file keeps
what is specific to the change.

## 1. Three modules beside `async_.py`

`poop/types/async_future.py` holds `Future` and `Task` and the helpers the
messages share; `poop/types/async_sync.py` the primitives;
`poop/types/async_queue.py` the queues. `Async` binds each class as a class
attribute, as `Itertools` binds its iterators.

## 2. Wrappers over the native objects

Each class holds CPython's object in `_raw`. A `Future` or `Task` reached from
`asyncio` (`current_task`, `wait`'s sets, a done callback) is wrapped through
a `WeakValueDictionary` keyed by the native's id, so the program sees one
wrapper per native while it holds it, and `==` and `set` behave as in Python.

## 3. Coroutines are built at the await

A coroutine method answers `later(make, name)`: a `Coroutine` whose native
coroutine is built only when awaited. A native coroutine made at the send and
dropped would warn even after its `Coroutine` was closed. The outer coroutine
carries Python's qualified name, so CPython's warning for a dropped one reads
`coroutine 'Queue.get' was never awaited`.

## 4. Running loop

`create_task`, `current_task`, `all_tasks`, `shield`, `as_completed` and
`Future()` check for a running loop first and refuse in POOP's words, closing
every coroutine they were handed, since CPython's refusal leaves them
unawaited.
