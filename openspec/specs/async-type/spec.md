# async-type Specification

## Purpose
`Async`, the injected class that runs coroutines: its class-side messages
`run`, `sleep`, `gather` and `timeout`, the tasks, primitives and queues it
holds as `asyncio` does, what each answers, and what each refuses.

## Requirements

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

### Requirement: Async.run drives a coroutine to its answer
`Async.run(coroutine)` SHALL run the coroutine on a new event loop and
answer its value. It SHALL refuse a value that cannot be awaited, and SHALL
fail as CPython does when sent from inside a running coroutine.

#### Scenario: Running a method
- **WHEN** an async method `main` answers `42` and a program runs `Async.run(obj.main()).print()`
- **THEN** it prints `42`

#### Scenario: A value that cannot be awaited
- **WHEN** a program runs `Async.run(5)`
- **THEN** a `TypeError` is raised reading `#run expects a coroutine, got an int`

#### Scenario: Run inside run
- **WHEN** an async method sends `Async.run(obj.other())`
- **THEN** a `RuntimeError` is raised reading `asyncio.run() cannot be called from a running event loop`

### Requirement: Async.sleep suspends and answers its result
`Async.sleep(delay, result=none)` SHALL answer a coroutine that, awaited,
suspends for `delay` seconds and answers `result`. `delay` SHALL be an `int`
or a `float`.

#### Scenario: Answers none by default
- **WHEN** an async method prints `Async.sleep(0).await_().is_none()`
- **THEN** it prints `True`

#### Scenario: Answers the given result
- **WHEN** an async method prints `Async.sleep(0, "done").await_()`
- **THEN** it prints `done`

#### Scenario: A delay of the wrong kind
- **WHEN** a program runs `Async.sleep("1")`
- **THEN** a `TypeError` is raised reading `#sleep expects a number, got a str`

### Requirement: Async.gather awaits coroutines together
`Async.gather(*coroutines)` SHALL answer a coroutine that, awaited, runs the
given coroutines concurrently and answers a `List` of their values in the
order given. The first failure SHALL propagate, as CPython's does.

#### Scenario: Values in order
- **WHEN** `a` answers `1` after `Async.sleep(0.02)`, `b` answers `2` after `Async.sleep(0.01)`, and an async method runs `Async.gather(obj.a(), obj.b()).await_().repr().print()`
- **THEN** it prints `[1, 2]`

#### Scenario: Concurrently
- **WHEN** three coroutines each await `Async.sleep(0.1)` and are gathered
- **THEN** the gather completes in well under 0.3 seconds

#### Scenario: A mapped collection is gathered
- **WHEN** an async method runs `Async.gather(*[1, 2].map(lambda n: obj.double(n))).await_().repr().print()` with `double` answering `n * 2`
- **THEN** it prints `[2, 4]`

#### Scenario: A value that cannot be awaited
- **WHEN** a program runs `Async.gather(obj.a(), 5)`
- **THEN** a `TypeError` is raised reading `#gather expects coroutines, got an int`

### Requirement: Async.timeout answers a Timeout
`Async.timeout(delay)` SHALL answer a `Timeout` for `delay` seconds, where
`delay` is an `int`, a `float` or `None`. Its behaviour is the
`timeout-type` capability's.

#### Scenario: Its class
- **WHEN** a program prints `Async.timeout(1).class_().name()`
- **THEN** it prints `Timeout`

### Requirement: A refusal from Async leaves no coroutine unawaited
When `Async.run` or `Async.gather` refuses a send, it SHALL close every
coroutine it was handed, so the refusal is not followed by CPython's
`RuntimeWarning` that a coroutine was never awaited.

#### Scenario: Gather refuses a later argument
- **WHEN** a program runs `Async.gather(obj.a(), 5)`
- **THEN** a `TypeError` is raised reading `#gather expects coroutines, got an int`, and no `RuntimeWarning` naming `a` is emitted

#### Scenario: Run inside run
- **WHEN** an async method sends `Async.run(obj.other())`
- **THEN** a `RuntimeError` is raised reading `asyncio.run() cannot be called from a running event loop`, and no `RuntimeWarning` naming `other` is emitted

### Requirement: Async.run and Async.gather accept an awaited Try
`Async.run` and `Async.gather` SHALL accept a `Try` wherever they accept a
coroutine, and SHALL run it as an awaited `Try` runs, its block's coroutine
awaited inside the guard.

#### Scenario: Running a Try
- **WHEN** an async method `fails` raises `ValueError("x")` and a program prints `Async.run(Try(lambda: obj.fails()).except_(ValueError, lambda e: "caught"))`
- **THEN** it prints `caught`

#### Scenario: Gathering a Try
- **WHEN** an async method runs `Async.gather(self.answer(), Try(lambda: self.fails()).except_(ValueError, lambda e: 0)).await_().repr().print()` with `answer` answering `42`
- **THEN** it prints `[42, 0]`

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

### Requirement: Async holds TaskGroup and to_thread
`Async.TaskGroup()` SHALL build a group entered with `AsyncWith`, whose
`create_task` starts a task in it; leaving SHALL wait for every task, and a
failure SHALL cancel the others and be raised with the rest as an
`ExceptionGroup`. `Async.to_thread(block, *args, **kwargs)` SHALL answer a
coroutine that runs the block on a thread (ADR 270).

#### Scenario: Waiting for the group's tasks
- **WHEN** an async method enters `AsyncWith(lambda: Async.TaskGroup())` and starts two tasks with `tg.create_task`
- **THEN** both tasks are done when the body's coroutine is awaited, and each `result()` answers its value

#### Scenario: A failing task
- **WHEN** one task in the group raises `ZeroDivisionError` while another sleeps
- **THEN** the sleeping task is cancelled, and `Try(...).except_star(ZeroDivisionError, h)` hands `h` a group holding the failure

#### Scenario: Running a block on a thread
- **WHEN** an async method runs `Async.to_thread(lambda x: x + 1, 41).await_().print()`
- **THEN** it prints `42`

#### Scenario: Something that is not a block
- **WHEN** a program runs `Async.to_thread(5)`
- **THEN** a `TypeError` is raised reading `#to_thread takes a block to run on a thread, got an int — write .to_thread(lambda: …)`

### Requirement: Async holds asyncio's streams and servers
`Async.open_connection` and `Async.open_unix_connection` SHALL answer a
coroutine of a `StreamReader` and a `StreamWriter`; `Async.start_server` and
`Async.start_unix_server` SHALL answer a coroutine of a `Server` that hands
each client's reader and writer to a block. A short read SHALL raise
`Async.IncompleteReadError`, an `EOFError`, and an `OSError` SHALL be raised as
its mirror (ADR 271).

#### Scenario: A client and a server talk
- **WHEN** a server started with `Async.start_server(self.echo, "127.0.0.1", 0)` writes back each line upper-cased, and a client from `Async.open_connection` writes `b"hello\n"`
- **THEN** the client's `readline().await_()` answers `b'HELLO\n'`

#### Scenario: A short read
- **WHEN** the peer sends three bytes and closes, and the reader awaits `readexactly(5)`
- **THEN** `Async.IncompleteReadError` is raised, with `partial` `b'abc'` and `expected` `5`

#### Scenario: A refused connection
- **WHEN** a program awaits `Async.open_connection` to a port nobody listens on
- **THEN** `ConnectionRefusedError` is raised

#### Scenario: Data that is not bytes
- **WHEN** a program sends `write("text")` to a `StreamWriter`
- **THEN** a `TypeError` is raised reading `#write takes a bytes, a bytearray or a memoryview, got a str`

### Requirement: Async holds asyncio's subprocesses
`Async.create_subprocess_exec` and `Async.create_subprocess_shell` SHALL answer
a coroutine of a `Process`, whose `stdin` is a `StreamWriter` and whose
`stdout` and `stderr` are `StreamReader`s when they are
`Async.subprocess.PIPE`. `communicate(input)` SHALL answer a tuple of what the
child wrote, and `wait()` its exit status (ADR 272).

#### Scenario: Talking to a child
- **WHEN** an async method starts `Async.create_subprocess_exec("cat", stdin=Async.subprocess.PIPE, stdout=Async.subprocess.PIPE)` and prints `p.communicate(b"meow").await_()`
- **THEN** it prints `b'meow' None`

#### Scenario: A missing program
- **WHEN** a program awaits `Async.create_subprocess_exec("no-such-program-poop")`
- **THEN** `FileNotFoundError` is raised

#### Scenario: Text mode
- **WHEN** a program runs `Async.create_subprocess_exec("ls", text=True)`
- **THEN** a `ValueError` is raised reading `#create_subprocess_exec's text must be False, since its pipes carry bytes`
