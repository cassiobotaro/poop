# 347. Unittest holds IsolatedAsyncioTestCase

Date: 2026-12-27

## Status

Accepted

Amends [196. Unittest runs a program's test cases](0196-unittest-runs-a-program-s-test-cases.md)

## Context

ADR 196 left out `IsolatedAsyncioTestCase` because `Async` hands out no event loop. The case hands out none either: it runs one. Without it, a program tests an async method with `Async.run(self.check())` in each test, and a lock or a task made in `setUp` belongs to another loop. The project owner chose to bring it in.

## Decision

- `Unittest.IsolatedAsyncioTestCase` is a `TestCase` whose tests may be `async def`. Each test has an event loop, which `asyncSetUp`, the test, `asyncTearDown` and the cleanups share. A test written with `def` runs outside the loop, as in Python.
- `addAsyncCleanup(block, *args, **kwargs)` sends a block after the test and awaits the coroutine it answers. `enterAsyncContext(cm)` answers a coroutine that enters the manager, and exits it after the test.
- `TestCase` answers `addCleanup(block, *args, **kwargs)`, which ADR 196 also left out, since the async cleanups run among its own.
- An `asyncSetUp`, an `asyncTearDown` or a cleanup that answers nothing to await is refused with `asyncSetUp answered none, which cannot be awaited — write it as async def`.

`loop_factory` stays out, with the event loop.

## Consequences

- `Unittest.main` finds and runs these cases among the others, in the order it had.
- The loop runs in `asyncio`'s debug mode, as Python's does, so a step that blocks for more than 100 ms is logged.
