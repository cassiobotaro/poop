# 300. A bare yield hands out POOP's None

Date: 2026-12-24

## Status

Accepted

Amends [264. A generator is an iterator answering send, throw and close](0264-a-generator-is-an-iterator-answering-send-throw-and-close.md)

## Context

`yield` with no value hands out `None`. The parser writes no constant there, so nothing replaced it, and `g.next()` answered Python's own `None`, which answers no message: `g.next().is_none()` failed. A context manager that yields nothing gave `With`'s block the same native, and so did an async generator.

## Decision

A bare `yield` is rewritten to yield POOP's `None`, as a bare `return` returns it.

## Consequences

- What a generator hands out answers messages whether its `yield` had a value or not.
