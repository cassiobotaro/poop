# 350. An async method that yields answers an async generator

Date: 2026-12-13

## Status

Accepted

Amended by [361. A yield in a block a loop or branch runs is refused](0361-a-yield-in-a-block-a-loop-or-branch-runs-is-refused.md)

Amends [347. A generator is an iterator answering send, throw and close](0347-a-generator-is-an-iterator-answering-send-throw-and-close.md)

## Context

ADR 347 let a method or block yield and answer a `Generator`, but kept `yield` in an `async def` refused, and `no_loops` refused `async for` because no POOP value was an asynchronous iterator. Python writes both.

## Decision

- An `async def` method with `yield` in it answers an `AsyncGenerator`. `anext(default)`, `asend(value)`, `athrow(error)` and `aclose()` are Python's, each answering a `Coroutine` to await. Past the end, `anext()` raises `StopAsyncIteration`, now mirrored under `Exception`, and `anext(default)` answers the default.
- `g.do(block)` and `Async.for_each(iterable, block)` are `async for`: each answers a coroutine that runs `block` on each value, awaiting a coroutine the block answers before the next value. `for_each` walks anything with `__aiter__`, a program's class included.
- The implicit `return none` is not appended to an async method that yields, since Python refuses a `return` with a value there.
- `no_yield` refuses only `yield from` in an `async def`, which Python refuses too; `no_loops` names the two substitutes for `async for`.

## Consequences

- A Python async generator and the `async for` over it have a POOP spelling.
- A loop around a `yield` still has none: every POOP loop runs a block, and a block that yields is a generator of its own.
- `Contextlib.asynccontextmanager` and `aclosing` can now be mirrored.
