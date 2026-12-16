# 265. Contextlib.contextmanager turns a generator into a manager

Date: 2026-12-13

## Status

Accepted

Amends [158. Contextlib is an injected class mirroring part of the contextlib module](0158-contextlib-is-an-injected-class-mirroring-part-of-the-contextlib-module.md)

Amended by [268. Contextlib.asynccontextmanager and aclosing are entered with AsyncWith](0268-contextlib-asynccontextmanager-and-aclosing-are-entered-with-asyncwith.md)

## Context

ADR 158 left `contextmanager` out of `Contextlib`, since it turns a generator into a manager and POOP had no `yield`. ADR 259 lets a program decorate with any expression, and ADR 264 lets a method or block yield and answer a `Generator`.

## Decision

- `Contextlib.contextmanager(function)` answers a block that, called, answers a `GeneratorContextManager`, which `With` enters. The block binds its receiver when it stands in a class body, so `@Contextlib.contextmanager` decorates a method.
- Entering runs the function to its first `yield` and hands the body what it yielded. Leaving runs the rest; a failure in the body is thrown in at the `yield`, as Python's does.
- A function that does not yield is refused with `#contextmanager's function must yield, got an int`.
- `asynccontextmanager` stays out until POOP can write an async generator.

## Consequences

- A Python program's `@contextmanager` runs unchanged under `With`.
- A POOP body cannot catch what is thrown at its `yield`, so cleanup after the `yield` runs only when the body succeeds.
