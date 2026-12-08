# contextlib-type Specification

## Purpose

`Contextlib`, the injected class that mirrors Python's `contextlib` module: what it answers and what it refuses.

## Requirements

### Requirement: Contextlib is reachable and has no instances
`Contextlib` SHALL be in scope in every program with no import, SHALL answer
`Contextlib` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Contextlib.name().print()`
- **THEN** it prints `Contextlib`

#### Scenario: Instantiating it
- **WHEN** a program runs `Contextlib()`
- **THEN** a `TypeError` is raised reading `Contextlib has no instances — send its functions to the class, as in Contextlib.suppress(KeyError)`

### Requirement: Its managers are entered with With
`suppress`, `closing`, `nullcontext`, `chdir`, `redirect_stdout`,
`redirect_stderr` and `ExitStack` SHALL be entered and exited by `With` as
Python's `with` enters them.

#### Scenario: Dropping a failure
- **WHEN** a program runs `With(lambda: Contextlib.suppress(KeyError)).do(lambda _: {}.at("x")).print()`
- **THEN** it prints `None`

#### Scenario: Unwinding a stack
- **WHEN** a program runs `With(lambda: Contextlib.ExitStack()).do(lambda s: [s.callback(lambda: "b".print()), "a".print()])`
- **THEN** it prints `a`, then `b`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int as an exception class
- **WHEN** a program runs `Contextlib.suppress(5)`
- **THEN** a `TypeError` is raised reading `#suppress expects exception classes, got an int`

### Requirement: An AsyncExitStack is entered with AsyncWith
`Contextlib.AsyncExitStack` SHALL be entered and exited by `AsyncWith`, SHALL
answer `ExitStack`'s messages, and SHALL answer a coroutine to
`enter_async_context` and `aclose`. The blocks it unwinds SHALL answer
coroutines.

#### Scenario: Unwinding asynchronous callbacks
- **WHEN** an async method runs `stack.push_async_callback(self.bye, "ana")` on the stack `AsyncWith(lambda: Contextlib.AsyncExitStack())` hands it, where `bye` prints `"bye " + who`
- **THEN** it prints `bye ana` when the body ends

#### Scenario: Entering an asynchronous manager
- **WHEN** an async method runs `stack.enter_async_context(self.lock).await_()` with `self.lock = Async.Lock()`, then `self.lock.locked().print()`
- **THEN** it prints `True`, and the lock is released when the stack unwinds

#### Scenario: A block that answers no coroutine
- **WHEN** a program pushes `s.push_async_callback(lambda: 5)` and awaits `s.aclose()`
- **THEN** a `TypeError` is raised reading `#push_async_callback's block answered an int, which cannot be awaited — hand it an async method`
