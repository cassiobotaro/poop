# range-type Specification

## Purpose
The messages a `Range` answers in POOP, mirroring CPython's `range` and the
collection protocol every other sequence in the language follows.

## Requirements

### Requirement: An empty range is falsy
A `Range` SHALL be falsy when it holds no element and truthy otherwise, so
`not_` and `assert_` read it as every other collection.

#### Scenario: not_ on an empty range
- **WHEN** a program prints `range(0).not_()` and `range(5, 2).not_()`
- **THEN** both print `True`

#### Scenario: assert_ on an empty range
- **WHEN** a program runs `range(0).assert_("empty")`
- **THEN** an `AssertionError` is raised reading `empty`

#### Scenario: A non-empty range is truthy
- **WHEN** a program prints `range(3).not_()`
- **THEN** it prints `False`

### Requirement: includes answers membership
`includes(x)` on a `Range` SHALL answer whether `x` is one of its elements,
admitting a `Boolean` as the integer it stands for.

#### Scenario: A held element
- **WHEN** a program prints `range(0, 10, 2).includes(4)` and `range(2).includes(True)`
- **THEN** both print `True`

#### Scenario: An absent element
- **WHEN** a program prints `range(0).includes(0)` and `range(0, 10, 2).includes(5)`
- **THEN** both print `False`

### Requirement: A range answers its length and its truth whatever its size
`len()` SHALL answer the number of elements of a range as an `int`, and the
truth of a range SHALL be whether it has any, for a range of any size,
including one with more elements than CPython's own length can count.

#### Scenario: The length of a huge range
- **WHEN** a program runs `range(10**30).len().print()`
- **THEN** the output is `1000000000000000000000000000000`

#### Scenario: A step
- **WHEN** a program runs `range(0, 10**30, 7).len().print()`
- **THEN** the output is `142857142857142857142857142858`

#### Scenario: A descending range
- **WHEN** a program runs `range(10**30, 0, -1).len().print()`
- **THEN** the output is `1000000000000000000000000000000`

#### Scenario: The truth of a huge range
- **WHEN** a program runs `bool(range(10**30)).print()` and then `range(10**30).not_().print()`
- **THEN** the output is `True`, then `False`

#### Scenario: An index past the end of a huge range
- **WHEN** a program runs `range(10**30).at(10**31)`
- **THEN** an `IndexError` is raised reading `range has no element at 10000000000000000000000000000000 — it has 1000000000000000000000000000000 elements`
