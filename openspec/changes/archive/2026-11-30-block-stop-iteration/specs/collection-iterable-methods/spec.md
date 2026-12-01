# Spec Delta

## ADDED Requirements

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
