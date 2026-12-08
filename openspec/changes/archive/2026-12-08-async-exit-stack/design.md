# Design

The decision is ADR 250
(`doc/adr/0250-contextlib-async-exit-stack-is-entered-with-asyncwith.md`).

## 1. The stack wraps Python's

`AsyncExitStack` holds a `contextlib.AsyncExitStack`, as `ExitStack` holds
Python's. Its synchronous messages are `ExitStack`'s. `enter_async_context`
and `aclose` answer `Coroutine._of(...)`, the wrapper an async method answers,
so a program sends them `await_`. `__aenter__` and `__aexit__` are written as
coroutines, which `AsyncWith` awaits.

## 2. Blocks are awaited behind a guard

`push_async_exit` and `push_async_callback` hand Python a coroutine function
that calls the program's block and awaits what it answered, after checking it
can be awaited, so a block that answers a value is refused naming the message
instead of in `await`'s words.
