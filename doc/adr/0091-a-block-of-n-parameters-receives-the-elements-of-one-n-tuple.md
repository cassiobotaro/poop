# 91. A block of N parameters receives the elements of one N-tuple

Date: 2026-12-07

## Status

Accepted

## Context

`items`, `enumerate` and `zip` answer tuples. Python takes one apart in the `for` target, `for k, v in d.items()`, and POOP bans `for` (ADR 28). A lambda cannot take its parameter apart, so `d.items().do(lambda k, v: …)` answered `block expects 2 arguments, got 1`, and programs read the halves with `pair.at(0)` and `pair.at(1)`. Three examples did, and `MIGRATION.md` taught it. Smalltalk walks the same pairs with a two-argument block, `keysAndValuesDo: [:k :v | …]`, and POOP's hint for that selector pointed at `#items`, where the two-argument block failed.

Three shapes were weighed:

- **New messages**, such as `keys_and_values_do` and an indexed `do`. Each covers one walk and one message: `map`, `filter`, `find`, `all`, `any` and every `key=` would need a twin, and the names are Smalltalk's, against ADR 8.
- **A spread on every call.** A block handed a tuple would always receive its elements when it takes more than one parameter. It changes calls that bind today, such as a two-parameter block with a default for its second parameter.
- **A spread after the call fails to bind.** The call is first made as written. Only when it fails to bind, with one positional argument that is a tuple whose length the block's positional parameters accept, is it made again with the elements.

## Decision

We will spread a lone tuple into a block's parameters after the call with the tuple fails to bind, in `Block.__call__`. The rule holds for every message that hands a block one element, with no message of its own. The spread needs a tuple of two or more elements, a count the block accepts, and no keyword-only parameter left required. A `list` is not spread: a tuple is a record whose positions mean something, and a list is a collection of like items.

The spread call is made outside the handler of the binding failure, so a failure in the block's body carries no chain link from it.

A method read off an object is not spread. A `_MethodBlock` rewords its binding failure with the method's own name (ADR 45).

## Consequences

- `d.items().do(lambda k, v: …)`, `xs.enumerate().do(lambda i, x: …)` and `xs.zip(ys).map(lambda a, b: a + b)` run. A call that bound before binds the same way, and one that fails without the spread is refused with the sentence it had.
- A working call costs nothing more: the check runs only on the failure path.
- The Smalltalk hints for `doWithIndex`, `withIndexDo`, `keysAndValuesDo`, `withDo` and `withCollect` name a two-argument block.
- A block that takes two parameters by mistake runs when it is handed a pair. That mistake was named before only by its count.
