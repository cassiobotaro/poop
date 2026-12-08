## MODIFIED Requirements

### Requirement: Async is reachable and has no instances
`Async` SHALL be in scope in every program with no import, and SHALL refuse
to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Async.name().print()`
- **THEN** it prints `Async`

#### Scenario: Instantiating it
- **WHEN** a program runs `Async()`
- **THEN** a `TypeError` is raised reading `Async has no instances — send its messages to the class, as in Async.run(obj.main())`

#### Scenario: Shadowing it
- **WHEN** a program contains `Async = 1`
- **THEN** validation fails as it does for `Try = 1`

## ADDED Requirements

### Requirement: Async starts tasks
`Async.create_task(coroutine, *, name=None, eager_start=None)` and
`Async.Task(coroutine)` SHALL answer a `Task` running the coroutine on the
running event loop. A `Task` SHALL answer `result`, `exception`, `done`,
`cancelled`, `cancel`, `add_done_callback`, `remove_done_callback`,
`get_name`, `set_name`, `cancelling` and `uncancel`, and SHALL be awaited
with `.await_()`. `Async.current_task()` SHALL answer the running `Task`,
the same one each time, and `Async.all_tasks()` a `set` of them.

#### Scenario: A named task
- **WHEN** an async method runs `t = Async.create_task(self.work(1), name="w")`, then prints `t`, `t.get_name()` and `t.await_()`
- **THEN** it prints `<Task>`, `w` and `1`

#### Scenario: Cancelling
- **WHEN** a running task is sent `cancel("stop")` and awaited inside `Try(lambda: t).except_(CancelledError, lambda e: e.kind().name())`
- **THEN** the `Try` answers `CancelledError` and `t.cancelled()` answers `True`

#### Scenario: Outside a running loop
- **WHEN** a program runs `Async.create_task(obj.work(0))` at module level
- **THEN** a `RuntimeError` is raised reading `no running event loop — send #create_task inside an async method`, and no `RuntimeWarning` is emitted

#### Scenario: A value that is not a coroutine
- **WHEN** an async method runs `Async.create_task(5)`
- **THEN** a `TypeError` is raised reading `#create_task expects a coroutine, got an int`

### Requirement: Async answers futures
`Async.Future()` SHALL answer a `Future` inside a running loop, and refuse
outside one with `no running event loop — send #Future inside an async method`.
`set_exception` SHALL take a caught `Error`, an exception class or an instance
of one, and `exception()` SHALL answer an `Error` or `none`.

#### Scenario: Set and awaited
- **WHEN** an async method sets `f.set_result(7)` on `f = Async.Future()` and prints `f.await_()`
- **THEN** it prints `7`

#### Scenario: Set twice
- **WHEN** a future already set is sent `set_result(2)`
- **THEN** an `Async.InvalidStateError` is raised

#### Scenario: Not an exception
- **WHEN** a program sends `set_exception(5)` to a future
- **THEN** a `TypeError` is raised reading `#set_exception expects an exception, got an int`

### Requirement: Async waits on tasks
`Async.wait_for(aw, timeout)` SHALL answer a coroutine that answers what `aw`
answers or fails with `TimeoutError`. `Async.wait(fs, *, timeout=None,
return_when=Async.ALL_COMPLETED)` SHALL answer a coroutine answering a
`tuple` of the done and pending `set`s. `Async.shield(aw)` SHALL answer a
`Future`. `Async.as_completed(fs, *, timeout=None)` SHALL answer a one-shot
`<as_completed>` iterator of coroutines in finishing order.

#### Scenario: A timeout
- **WHEN** an async method awaits `Try(lambda: Async.wait_for(self.work(50), 0.01)).except_(TimeoutError, lambda e: "late")`
- **THEN** it answers `late`

#### Scenario: First completed
- **WHEN** `wait` is sent a slow and a fast task with `return_when=Async.FIRST_COMPLETED`
- **THEN** the first set holds the fast task and the second the slow one

#### Scenario: A coroutine handed to wait
- **WHEN** an async method runs `Async.wait([self.work(0)])`
- **THEN** a `TypeError` is raised reading `#wait expects tasks or futures, got a coroutine — wrap it with Async.create_task`

#### Scenario: Finishing order
- **WHEN** an async method walks `Async.as_completed([self.work(3), self.work(1)])` and awaits each item
- **THEN** it answers `1`, then `3`

### Requirement: Async holds the synchronization primitives
`Async.Lock`, `Async.Event`, `Async.Condition`, `Async.Semaphore`,
`Async.BoundedSemaphore` and `Async.Barrier` SHALL answer Python's methods;
a method that is a coroutine in Python SHALL answer a `Coroutine`. Locks,
conditions, semaphores and barriers SHALL be entered with `AsyncWith`.
`Barrier`'s `parties`, `n_waiting` and `broken` SHALL be attributes.

#### Scenario: A lock guards two coroutines
- **WHEN** two coroutines are gathered, each running its body inside `AsyncWith(lambda: lock)`
- **THEN** both answer, and `lock.locked()` answers `False` afterwards

#### Scenario: An extra release
- **WHEN** a program sends `release()` to a fresh `Async.BoundedSemaphore()`
- **THEN** a `ValueError` is raised reading `BoundedSemaphore released too many times`

#### Scenario: A broken barrier
- **WHEN** a barrier is sent `abort()` and then `wait()` is awaited
- **THEN** an `Async.BrokenBarrierError` is raised

### Requirement: Async holds the queues
`Async.Queue`, `Async.LifoQueue` and `Async.PriorityQueue` SHALL answer
Python's methods, with `put`, `get` and `join` answering a `Coroutine`, and
`maxsize` as an attribute. A dropped coroutine SHALL warn under Python's name.

#### Scenario: Full and empty
- **WHEN** a program sends `put_nowait` to a full `Async.Queue(maxsize=1)`, and `get_nowait` to an empty one
- **THEN** `Async.QueueFull` and `Async.QueueEmpty` are raised

#### Scenario: A dropped get
- **WHEN** a program runs `Async.Queue().get()` and drops the answer
- **THEN** CPython warns `coroutine 'Queue.get' was never awaited`

### Requirement: Async holds asyncio's constants and exceptions
`Async.FIRST_COMPLETED`, `Async.FIRST_EXCEPTION` and `Async.ALL_COMPLETED`
SHALL be `str` attributes. `Async.CancelledError` and `Async.TimeoutError`
SHALL be the mirrors a program names directly, and `InvalidStateError`,
`QueueEmpty`, `QueueFull`, `QueueShutDown` and `BrokenBarrierError` SHALL be
mirrors of `asyncio`'s classes under CPython's parents.

#### Scenario: The constants
- **WHEN** a program prints `Async.FIRST_COMPLETED`
- **THEN** it prints `FIRST_COMPLETED`

#### Scenario: The parents
- **WHEN** a program prints `Async.BrokenBarrierError.is_subclass(RuntimeError)`
- **THEN** it prints `True`
