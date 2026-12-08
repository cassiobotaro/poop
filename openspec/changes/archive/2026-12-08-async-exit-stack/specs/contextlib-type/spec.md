## ADDED Requirements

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
