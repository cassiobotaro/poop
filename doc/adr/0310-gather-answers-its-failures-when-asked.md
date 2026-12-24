# 310. gather answers its failures when asked

Date: 2026-12-24

## Status

Accepted

Amends [77. Async runs coroutines, named after the keyword, not the module](0077-async-runs-coroutines-named-after-the-keyword-not-the-module.md)

## Context

`asyncio.gather(…, return_exceptions=True)` puts a coroutine's exception in the list of answers, so one failure does not lose the others. `Async.gather` took no such keyword, and a program had to guard each coroutine itself.

## Decision

`Async.gather(*coroutines, return_exceptions=False)` takes Python's keyword. A failure in the list is the error a handler is given: it answers `message`, `class_name` and `is_instance`, and `raise_` raises it again.

## Consequences

- A Python program that gathers with `return_exceptions=True` runs with `Async.gather`.
