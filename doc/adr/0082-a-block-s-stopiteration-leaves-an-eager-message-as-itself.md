# 82. A block's StopIteration leaves an eager message as itself

Date: 2026-11-30

## Status

Accepted

## Context

`do`, `all`, `any` and `find` send a block to each element of a collection. Each handed the block to a native consumer: `do` drained `map(block, items)` into a `deque`, `all` and `any` called the builtin over the same `map`, and `find` called `next` on a generator expression.

A native consumer reads a `StopIteration` as its source running out, and a block can raise one: `it.next()` sent to an exhausted iterator does. With such a block `do` stopped without visiting the remaining elements and raised nothing, `all` answered `True`, `any` answered `False`, and a `Try` around the send caught nothing. `find` answered `RuntimeError: generator raised StopIteration`, the sentence PEP 479 gives a generator.

ADR 23 settled the same block for `Map` and `Filter`. A view is a generator and cannot let a `StopIteration` through, so it answers `RuntimeError: a block ran off the end of an iterator — ask #has_next before #next`. ADR 30 gave an exhausted iterator its own sentence: `list_iterator is exhausted — send #next with a default, or ask #has_next`.

An eager message runs its block at once, where a lazy view runs it when walked. The other eager messages (`reduce`, `sorted`, `sort`, `min`, `max`, `while_true` and `while_false`) call the block from a frame that is no iterator's. A `StopIteration` the block raises leaves them as itself, with the iterator's sentence. CPython's `for`, which `do` replaces, also lets a `StopIteration` raised in its body propagate.

On a 1000-element list with a block that answers its argument, best of seven runs in one session, the native drain took 452 ns per element. A plain `for` loop in the method took 485 ns, and the views' guarded call around each element took 575 ns.

## Decision

We will let a `StopIteration` raised by a block leave `do`, `all`, `any` and `find` as the `StopIteration` it is. Each of the four walks its elements with a plain loop in its own frame, so the exception reaches the caller without passing through a native consumer.

We will not give the four messages the views' `RuntimeError`. It would split the eager messages into two groups with two answers, it would replace a sentence that names the iterator with one that names none, and it is the slowest of the three spellings measured.

The lazy views keep the answer ADR 23 gave them.

## Consequences

A program that ran to its end after a `do` stopped early, or after `all` or `any` answered wrongly, now fails with `StopIteration` at the line that sent the block.

`except_(StopIteration, handler)` around the send catches an exhausted iterator's `StopIteration` in every eager message.

The same block has two answers, by the kind of message. An eager message answers `StopIteration`, and a `Map` or a `Filter` answers `RuntimeError` when it is walked. `MIGRATION.md` states both.

`do` costs about 35 ns more per element, 8% on a block that does nothing.

A native consumer written back into one of the four methods brings the silent stop back. `tests/test_types/test_iterable_mixin.py` sends a raising block through the four messages to each kind of receiver.
