# 250. Contextlib.AsyncExitStack is entered with AsyncWith

Date: 2026-12-08

## Status

Accepted

Amends [221. Contextlib is an injected class mirroring part of the contextlib module](0221-contextlib-is-an-injected-class-mirroring-part-of-the-contextlib-module.md)

## Context

ADR 221 mirrored `contextlib`'s managers and left `AsyncExitStack` for a later change: its asynchronous half fits `AsyncWith` (ADR 80), and the managers it enters are the ones `Async` answers, such as `Async.Lock()` and `Async.timeout(delay)`.

A Python program awaits `stack.enter_async_context(cm)`, `stack.aclose()` and the callbacks it pushes with `push_async_callback`. A POOP block cannot await; an async method can, and answers a coroutine that a program sends `await_` to (ADR 75).

## Decision

`Contextlib.AsyncExitStack` is a POOP type built by calling it, entered with `AsyncWith` as Python enters it with `async with`.

- It answers what `ExitStack` answers, `enter_context`, `push`, `callback` and `pop_all`, which a pushed manager or block unwinds with the rest.
- `enter_async_context(cm)` and `aclose()` answer a coroutine, as Python's do. `enter_async_context` checks the asynchronous protocol as `AsyncWith` checks it, so a value that is no manager is refused in POOP's words.
- `push_async_exit` takes an asynchronous manager, or a block over a failure's kind, error and trace that answers a coroutine; the value that coroutine answers decides whether the failure is dropped. `push_async_callback` takes a block that answers a coroutine, usually an async method, and the arguments to call it with.
- A block that answers no coroutine is refused when the stack unwinds, naming the message: `#push_async_callback's block answered an int, which cannot be awaited — hand it an async method`.

## Consequences

- A program that acquires several asynchronous resources releases them together, last in first out.
- `aclosing` stays out: POOP has no async generator for it to close.
- `contextlib.__all__` less the names ADR 221 leaves out, now without `AsyncExitStack`, is what `tests/test_types/test_contextlib.py` holds `Contextlib` to.
