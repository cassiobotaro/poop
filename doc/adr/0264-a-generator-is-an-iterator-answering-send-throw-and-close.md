# 264. A generator is an iterator answering send, throw and close

Date: 2026-12-13

## Status

Accepted

Amended by [267. An async method that yields answers an async generator](0267-an-async-method-that-yields-answers-an-async-generator.md)

Amended by [278. A yield in a block a loop or branch runs is refused](0278-a-yield-in-a-block-a-loop-or-branch-runs-is-refused.md)

Amended by [300. A bare yield hands out POOP's None](0300-a-bare-yield-hands-out-poop-s-none.md)

## Context

`no_yield` refused `yield` and `yield from` everywhere, naming `col.do(block)` and `col.map(block)`. A method that yields answers CPython's generator, a native object no message reaches, and nothing in POOP made it a POOP value.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements, and guards only introspection and the interpreter's internals. A generator is neither. POOP already has one-shot iterators that answer `next`, `has_next` and the collection protocol (ADR 30), and an async method is made to answer a `Coroutine` where its class is built (ADR 76).

## Decision

- A method that yields answers a `Generator`, wrapped where its class is built, as an async method is, so a send, `super()`, `get_attr`, a static method, a class method and a property getter all answer it. A block that yields is wrapped where it is written.
- `Generator` is a one-shot iterator printed as `<generator>`. It adds Python's `send`, `throw` and `close`. `send(None)` starts it, as Python's does.
- A generator that `has_next` looked ahead in refuses `send` and `throw` with `generator holds a value #has_next looked ahead to — send #next for it before #send`: the body has already run to its next `yield`, and a value sent now would land after it.
- A `yield` that `next` resumed answers `None`. A generator's `return` value is the `value` of the `StopIteration` that ends it, and a caught or built `StopIteration` answers `value`; an exhausted iterator's carries none, its sentence being the message.
- A program's class that defines `__iter__` and no `iter` is given `iter`, as `__len__` gives `len`.
- `no_yield` refuses only a `yield` whose nearest function is an `async def`: an async generator would be a native no POOP value wraps.

## Consequences

- A Python program's generators and yielding `__iter__` run unchanged.
- `throw` hands the error back out: a POOP body cannot catch it at its `yield`, since a `Try`'s block is a function of its own.
- Async generators stay refused until something in POOP walks one.
