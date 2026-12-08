# itertools-type Specification

## Purpose

The injected `Itertools` class, which mirrors Python's `itertools` module, and
the lazy one-shot iterators it answers.

## Requirements

### Requirement: Itertools is reachable and has no instances
`Itertools` SHALL be in scope in every program with no import, SHALL answer
`Itertools` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Itertools.name().print()`
- **THEN** it prints `Itertools`

#### Scenario: Instantiating it
- **WHEN** a program runs `Itertools()`
- **THEN** a `TypeError` is raised reading `Itertools has no instances — send its functions to the class, as in Itertools.count(1)`

#### Scenario: Shadowing it
- **WHEN** a program contains `Itertools = 1`
- **THEN** validation fails as it does for `Try = 1`

### Requirement: Every itertools name is reachable on Itertools
`Itertools` SHALL answer every public name of Python 3.15's `itertools`
module, with the same parameters, and each SHALL answer a lazy one-shot POOP
iterator named after Python's class.

#### Scenario: chain
- **WHEN** a program runs `list(Itertools.chain([1, 2], (3,))).print()`
- **THEN** it prints `1 2 3`

#### Scenario: chain.from_iterable
- **WHEN** a program runs `list(Itertools.chain.from_iterable([[1], [2, 3]])).print()`
- **THEN** it prints `1 2 3`

#### Scenario: product answers tuples
- **WHEN** a program runs `list(Itertools.product("ab", repeat=2)).repr().print()`
- **THEN** it prints `[('a', 'a'), ('a', 'b'), ('b', 'a'), ('b', 'b')]`

#### Scenario: pairwise
- **WHEN** a program runs `list(Itertools.pairwise([1, 2, 3])).repr().print()`
- **THEN** it prints `[(1, 2), (2, 3)]`

#### Scenario: accumulate with a block
- **WHEN** a program runs `list(Itertools.accumulate([1, 2, 3], lambda a, b: a * b)).print()`
- **THEN** it prints `1 2 6`

#### Scenario: groupby with a key block
- **WHEN** a program runs `Itertools.groupby(["ab", "ac", "b"], key=lambda w: w.at(0)).do(lambda k, g: (k, list(g)).print())`
- **THEN** it prints `a ['ab', 'ac']` and `b ['b']`

#### Scenario: The class name is Python's
- **WHEN** a program runs `Itertools.count().class_name().print()`
- **THEN** it prints `count`

### Requirement: The infinite iterators are lazy
`count`, `cycle` and `repeat` without `times` SHALL be walked only as far as
the program asks, and SHALL print without being walked.

#### Scenario: count answers next
- **WHEN** a program runs `c = Itertools.count(10, 5)` then `c.next().print()` twice
- **THEN** it prints `10` then `15`

#### Scenario: count is printed without walking it
- **WHEN** a program runs `Itertools.count().print()`
- **THEN** it prints `<count>`

#### Scenario: islice bounds an infinite iterator
- **WHEN** a program runs `list(Itertools.islice(Itertools.cycle("ab"), 5)).print()`
- **THEN** it prints `a b a b a`

### Requirement: Arguments are checked in POOP's words
A wrong kind of argument SHALL be refused naming the message, and a block that
raises `StopIteration` SHALL be reported rather than end the iterator.

#### Scenario: A scalar where a collection goes
- **WHEN** a program runs `Itertools.cycle(5)`
- **THEN** a `TypeError` is raised reading `#cycle expects a collection, got an int`

#### Scenario: A non-block predicate
- **WHEN** a program runs `Itertools.takewhile(5, [1])`
- **THEN** a `TypeError` is raised reading `#takewhile expects a block, got an int — write .takewhile(lambda item: …)`

#### Scenario: A negative length
- **WHEN** a program runs `Itertools.combinations([1, 2], -1)`
- **THEN** a `ValueError` is raised reading `r cannot be negative`

#### Scenario: A strict batch runs short
- **WHEN** a program runs `list(Itertools.batched([1, 2, 3], 2, strict=True))`
- **THEN** a `ValueError` is raised reading `batched is strict: the last batch is incomplete`
