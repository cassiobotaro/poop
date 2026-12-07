# collection-iterable-methods Specification

## Purpose

The messages every POOP collection answers through the shared iterable
protocol: walking, mapping, folding and summing its elements.

## Requirements

### Requirement: sum never mutates an element or the start value
A collection's `sum()` SHALL add its elements with the binary `+` of the
running total, never with an in-place operation, so neither the first element
nor a `start` the program passed is changed by the sum, as `builtins.sum`
behaves.

#### Scenario: Summing lists leaves the first list alone
- **WHEN** a program runs `a = [1]`, `b = [2]`, `s = [a, b].sum()` and then `a.print()`
- **THEN** the output is `1`, and `s.is_identical(a).print()` prints `False`

#### Scenario: Summing with a start value leaves it alone
- **WHEN** a program runs `acc = [0]`, `[[1], [2]].sum(acc)` and then `acc.print()`
- **THEN** the output is `0`

#### Scenario: Numbers sum as before
- **WHEN** a program runs `[1, 2, 3].sum().print()`
- **THEN** the output is `6`

### Requirement: find answers a default on a miss
`find(block, default=…)` SHALL answer `default` when no element satisfies
the block, and the first satisfying element otherwise, so a program can tell
"nothing matched" from "matched `none`"; without `default`, a miss SHALL
answer `none` as before.

#### Scenario: A miss with a default
- **WHEN** a program prints `[1, 2].find(lambda x: x > 5, default=0)`
- **THEN** it prints `0`

#### Scenario: A match that is none
- **WHEN** a program prints `[None, 1].find(lambda x: x.is_none(), default="missing")`
- **THEN** it prints `None`

#### Scenario: A miss without a default
- **WHEN** a program prints `[1, 2].find(lambda x: x > 5)`
- **THEN** it prints `None`

#### Scenario: default is keyword-only
- **WHEN** a program sends `find(lambda x: x, 0)` to `[1]`
- **THEN** a `TypeError` is raised reading `#find takes a block and an optional default= — write .find(lambda item: …, default=…)`

### Requirement: A block's StopIteration is not the end of the collection
`do`, `all`, `any` and `find` SHALL NOT read a `StopIteration` raised by
their block as the end of the collection. The exception SHALL leave the
message as the `StopIteration` it is, carrying the sentence it was raised
with, on every collection, iterator and lazy view that answers the message.
The elements before the failing one SHALL have been visited, and no later
element SHALL be.

#### Scenario: do raises where it used to stop in silence
- **WHEN** a program runs `e = [].iter()`, `[1, 2, 3].do(lambda x: e.next())` and then `"after".print()`
- **THEN** a `StopIteration` is raised reading `list_iterator is exhausted — send #next with a default, or ask #has_next`, and `after` is not printed

#### Scenario: all raises where it used to answer True
- **WHEN** a program runs `e = [].iter()` and then `[1, 2].all(lambda x: e.next()).print()`
- **THEN** a `StopIteration` is raised reading `list_iterator is exhausted — send #next with a default, or ask #has_next`, and `True` is not printed

#### Scenario: any raises where it used to answer False
- **WHEN** a program runs `e = [].iter()` and then `[1, 2].any(lambda x: e.next()).print()`
- **THEN** a `StopIteration` is raised reading `list_iterator is exhausted — send #next with a default, or ask #has_next`, and `False` is not printed

#### Scenario: find names no generator
- **WHEN** a program runs `e = [].iter()` and then `[1, 2].find(lambda x: e.next())`
- **THEN** a `StopIteration` is raised reading `list_iterator is exhausted — send #next with a default, or ask #has_next`, and no `RuntimeError` reading `generator raised StopIteration` is raised

#### Scenario: A StopIteration the block raises itself
- **WHEN** a program runs `[1, 2].do(lambda x: StopIteration.raise_("at two"))`
- **THEN** a `StopIteration` is raised reading `at two`

#### Scenario: The elements before the failing one were visited
- **WHEN** a program runs `[1, 2, 3].do(lambda x: (x == 2).if_true_if_false(lambda: StopIteration.raise_("at two"), lambda: x.print()))`
- **THEN** the output is `1`, a `StopIteration` is raised reading `at two`, and `3` is not printed

#### Scenario: A Try catches it
- **WHEN** a program runs `e = [].iter()` and then `Try(lambda: [1, 2].do(lambda x: e.next())).except_(StopIteration, lambda err: err.message().print()).run()`
- **THEN** the output is `list_iterator is exhausted — send #next with a default, or ask #has_next`

#### Scenario: Every receiver of the message answers the same way
- **WHEN** a program sends `do(lambda x: StopIteration.raise_("stop"))` to each of `(1, 2)`, `"ab"`, `b"ab"`, `{1, 2}`, `{1: 2}`, `range(2)`, `[1, 2].iter()` and `[1, 2].map(lambda x: x)`
- **THEN** each raises a `StopIteration` reading `stop`

#### Scenario: A lazy view walked by do keeps its own refusal
- **WHEN** a program runs `e = [].iter()` and then `[1, 2].map(lambda x: e.next()).do(lambda y: y.print())`
- **THEN** a `RuntimeError` is raised reading `a block ran off the end of an iterator — ask #has_next before #next`

### Requirement: A mutation during a walk is refused in POOP's words by every message that walks
`all`, `any`, `find`, `reduce`, `min` and `max` SHALL refuse a collection that
is changed while they walk it with the sentence `do` answers, naming the
collection.

#### Scenario: all over a dict that grows
- **WHEN** a program runs `d = {1: 2, 2: 3}` and then `d.all(lambda k: [d.at_put(k + 10, 0), True].at(1))`
- **THEN** a `RuntimeError` is raised reading `dict changed while it was being iterated — finish the iteration before adding or removing elements`

#### Scenario: any and find
- **WHEN** the same dict is sent `any(lambda k: [d.at_put(k + 10, 0), False].at(1))` or `find(lambda k: [d.at_put(k + 10, 0), False].at(1))`
- **THEN** each raises a `RuntimeError` reading `dict changed while it was being iterated — finish the iteration before adding or removing elements`

#### Scenario: reduce
- **WHEN** the same dict is sent `reduce(0, lambda a, k: d.at_put(k + 10, 0))`
- **THEN** a `RuntimeError` is raised reading `dict changed while it was being iterated — finish the iteration before adding or removing elements`

#### Scenario: min and max with a key block
- **WHEN** the same dict is sent `min(key=lambda k: [d.at_put(k + 10, 0), k].at(1))` or `max(key=lambda k: [d.at_put(k + 10, 0), k].at(1))`
- **THEN** each raises a `RuntimeError` reading `dict changed while it was being iterated — finish the iteration before adding or removing elements`

#### Scenario: A set
- **WHEN** a program runs `s = {1, 2}` and then `s.reduce(0, lambda a, k: s.add(k + 10))`
- **THEN** a `RuntimeError` is raised reading `set changed while it was being iterated — finish the iteration before adding or removing elements`

#### Scenario: A view is named as do names it
- **WHEN** a program runs `d = {1: 2, 2: 3}` and then `d.keys().all(lambda k: [d.at_put(k + 10, 0), True].at(1))`
- **THEN** a `RuntimeError` is raised reading `dict_keys changed while it was being iterated — finish the iteration before adding or removing elements`

### Requirement: reduce names the start value when the block is written alone
When `reduce` is sent one argument and that argument is a block, the refusal
SHALL say that the start value comes first, rather than that the block is
missing.

#### Scenario: A lone block
- **WHEN** a program runs `[1, 2].reduce(lambda a, b: a + b)`
- **THEN** a `TypeError` is raised reading `#reduce takes a start value first, then the block — write .reduce(start, lambda a, b: …)`

#### Scenario: A lone start value keeps its refusal
- **WHEN** a program runs `[1, 2].reduce(0)`
- **THEN** a `TypeError` is raised reading `#reduce expects a block, got nothing — write .reduce(lambda a, b: …)`
