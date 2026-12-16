# 201. Queue is an injected class whose queues never wait

Date: 2026-12-09

## Status

Accepted

Amended by [230. A queue waits as Python's does](0230-a-queue-waits-as-python-s-does.md)

## Context

A program that hands work from one part to another, in order, last first or by priority, keeps it in a queue. `Async` holds `asyncio`'s queues (ADR 128), which a coroutine waits on; outside a coroutine a program has `deque` and `Heapq`, but nothing that counts the tasks done or refuses a put past a bound. `import queue` is refused (ADR 9).

The project owner asked for the standard library modules that fit POOP and were still left out, `queue` among them, under the rules set for `Math` (ADR 94). `queue.__all__` holds seven names: `Queue`, `LifoQueue`, `PriorityQueue` and `SimpleQueue`, and the exceptions `Empty`, `Full` and `ShutDown`. The module is built for threads: `get` on an empty queue waits until another thread puts, `put` on a full one until another thread takes, for `timeout` seconds or forever, and `join` waits until another thread has sent `task_done` for every item put.

POOP has no threads (ADR 128). Nothing can put to a queue while a program waits on it, so a wait ends only with the answer it would give at once: after `timeout` seconds, `Empty` or `Full`; with no timeout, never.

## Decision

`Queue` is injected into every program beside the other injected classes. It has no instances. It is built as `Cmd` is (ADR 197): it holds `queue.__all__` as attributes, `Queue.Queue`, `Queue.LifoQueue`, `Queue.PriorityQueue`, `Queue.SimpleQueue`, `Queue.Empty`, `Queue.Full` and `Queue.ShutDown`.

Each queue wraps Python's own, keeps POOP values untouched, and answers its messages under Python's names: `put`, `put_nowait`, `get`, `get_nowait`, `qsize`, `empty`, `full`, `task_done`, `join` and `shutdown`, and `maxsize` as an attribute. A `SimpleQueue` answers the messages Python's answers, with no `full`, `task_done`, `join` or `shutdown`.

No message waits:

- `get` on an empty queue raises `Queue.Empty` at once, and `put` on a full one `Queue.Full`, whatever `block` and `timeout` say. Both are still checked, a `bool` and a non-negative number or none, so a program written for Python is refused where Python refuses it.
- `join` answers none when every item put has had its `task_done`. Otherwise it is refused with a `RuntimeError`, `#join would wait forever: 2 items have no task_done, and no other thread can send it`, where Python's would hang the program.

Waiting for `timeout` before raising was considered and rejected: it spends the time for the same answer. Refusing `get` with `block` true was rejected too: a program written for Python, which reads `Empty` as "nothing left", would stop instead of going on.

The exceptions are mirrors (`module_mirror`), so `except_(Queue.Empty, ...)` catches what `get` raises and `except_(Exception, ...)` catches all three. A `task_done` sent more times than items were put is refused in POOP's words, `#task_done was sent more times than items were put`, where Python's sentence names the call.

## Consequences

- `import queue` is answered with `import is forbidden — queue is already in scope as Queue, as in Queue.Queue()`. The general sentence lists `Queue`.
- A program's own class named `Queue` is refused as a shadow of an injected name.
- `Queue.Queue()` and `Async.Queue()` both answer `Queue` to `class_name`, as Python's `queue.Queue` and `asyncio.Queue` share their name. The first never waits; the second is waited on with `await_`.
- `tests/test_types/test_queue.py` holds `Queue` to `queue.__all__`.
