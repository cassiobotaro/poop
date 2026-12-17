# 278. A yield in a block a loop or branch runs is refused

Date: 2026-12-14

## Status

Accepted

Amends [264. A generator is an iterator answering send, throw and close](0264-a-generator-is-an-iterator-answering-send-throw-and-close.md)

Amended by [291. The yield refusal names filter](0291-the-yield-refusal-names-filter.md)

Amends [267. An async method that yields answers an async generator](0267-an-async-method-that-yields-answers-an-async-generator.md)

## Context

A block that yields answers a `Generator` of its own (ADR 264). POOP has no `for`, `while` or `if` statements: a loop and a branch are messages to blocks (ADR 28). A Python programmer who moves a loop's `yield` into the block, as in `xs.do(lambda x: (x % 2 == 0).if_true(lambda: (yield x)))`, made the block a generator that `do` and `if_true` run and throw away. The method had no `yield` of its own, so it answered `none` and yielded nothing, with no error. A `while_true` whose body yields never ran the body, since calling a generator block runs none of it, so the condition never changed and the program hung. ADR 267 recorded that a loop around a `yield` has none.

The project owner set the rule that POOP behaves as Python does, with stronger object-oriented elements. Python's `for` and `if` do not make a new function, so their `yield` belongs to the method.

## Decision

- `no_yield` refuses a `yield` or `yield from` whose nearest function is a block sent directly to `do`, `while_true`, `while_false`, `if_true`, `if_false`, `if_true_if_false`, `if_false_if_true`, `if_none`, `if_not_none`, `and_`, `or_`, `except_`, `except_star`, `else_` or `finally_`, or passed to `Try(...)`, with `yield in a block sent to #do makes the block a generator #do never walks, so the method yields nothing — yield from the method itself, as in yield from xs.select(lambda x: …)`.
- The check reads the selector, not the receiver: every one of these messages runs the block it is sent and walks no generator the block answers.
- A yielding block sent anywhere else, such as `Contextlib.contextmanager`, or kept in a variable, still answers a `Generator`.

## Consequences

- The silent empty generator and the hang become a refusal before the program runs, naming the message and the remedy.
- A method yields from a filtered or mapped collection with `yield from`, or from another generator method.
- A program's own class with a message under one of these selectors that wants a generator block is refused too; it takes the block through a variable or under another selector.
