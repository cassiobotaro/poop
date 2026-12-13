# 351. Contextlib.asynccontextmanager and aclosing are entered with AsyncWith

Date: 2026-12-13

## Status

Accepted

Amends [221. Contextlib is an injected class mirroring part of the contextlib module](0221-contextlib-is-an-injected-class-mirroring-part-of-the-contextlib-module.md)

Amends [348. Contextlib.contextmanager turns a generator into a manager](0348-contextlib-contextmanager-turns-a-generator-into-a-manager.md)

## Context

ADR 348 kept `asynccontextmanager` out of `Contextlib` until POOP could write an async generator, and ADR 221 left `aclosing` out for the same reason. ADR 350 lets an async method yield and answer an `AsyncGenerator`.

## Decision

- `Contextlib.asynccontextmanager(function)` answers a block that, called, answers an `AsyncGeneratorContextManager`, which `AsyncWith` enters. Like `contextmanager`, it binds its receiver in a class body, so `@Contextlib.asynccontextmanager` decorates an async method.
- Entering runs the async method to its first `yield` and hands the body what it yielded; leaving runs the rest, and a failure in the body is thrown in at the `yield`, as Python's does.
- A function that does not answer an async generator is refused with `#asynccontextmanager's function must be an async method that yields, got a coroutine`.
- `Contextlib.aclosing(thing)` hands the body `thing` and awaits `thing.aclose()` when the body ends. A `thing` that does not understand `#aclose` is refused as it is built, and an `aclose` that answers nothing to await is refused when the body ends.

## Consequences

- A Python program's `@asynccontextmanager` and `async with aclosing(...)` run under `AsyncWith`.
- `ContextDecorator` and the two abstract bases are still left out of `Contextlib`.
