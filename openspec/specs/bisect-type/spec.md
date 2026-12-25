# bisect-type Specification

## Purpose

`Bisect`, the injected class that mirrors Python's `bisect` module: its
functions as class-side messages, the sequences they search, the `list`
`insort` changes in place, and what each refuses.

## Requirements

### Requirement: Bisect is reachable and has no instances
`Bisect` SHALL be in scope in every program with no import, SHALL answer
`Bisect` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Bisect.name().print()`
- **THEN** it prints `Bisect`

#### Scenario: Instantiating it
- **WHEN** a program runs `Bisect()`
- **THEN** a `TypeError` is raised reading `Bisect has no instances — send its functions to the class, as in Bisect.bisect([1, 3, 5], 4)`

#### Scenario: Shadowing it
- **WHEN** a program contains `Bisect = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every bisect function is a message of Bisect
`Bisect` SHALL answer every name Python 3.15's `bisect` module exports as a
message under the same name and parameters, answering what `bisect` answers
as a POOP value.

#### Scenario: The leftmost insertion point
- **WHEN** a program runs `Bisect.bisect_left([1, 3, 3, 5], 3).print()`
- **THEN** it prints `1`

#### Scenario: The rightmost insertion point
- **WHEN** a program runs `Bisect.bisect([1, 3, 3, 5], 3).print()`
- **THEN** it prints `3`

#### Scenario: Searching a tuple between bounds
- **WHEN** a program runs `Bisect.bisect_right((1, 2, 3), 2, 0, 2).print()`
- **THEN** it prints `2`

#### Scenario: Searching by a key
- **WHEN** a program runs `Bisect.bisect([("ann", 20), ("bob", 31)], 30, key=lambda p: p.at(1)).print()`
- **THEN** it prints `1`

### Requirement: insort changes the program's own list in place
The `insort` functions SHALL insert into the `list` they are sent and answer
`None`.

#### Scenario: Inserting in order
- **WHEN** a program runs `xs = [1, 3, 5]`, `Bisect.insort(xs, 4)` and `xs.print()`
- **THEN** it prints `1 3 4 5`

#### Scenario: insort answers None
- **WHEN** a program runs `Bisect.insort_left([], 1).print()`
- **THEN** it prints `None`

### Requirement: A wrong argument is refused
A wrong kind of argument SHALL be refused as a `TypeError` in POOP's words; a
negative `lo` SHALL raise `bisect`'s own `ValueError`.

#### Scenario: A sequence that is not a list or a tuple
- **WHEN** a program runs `Bisect.bisect({1}, 1)`
- **THEN** a `TypeError` is raised reading `#bisect expects a sequence, got a set`

#### Scenario: Inserting into a tuple
- **WHEN** a program runs `Bisect.insort((1,), 1)`
- **THEN** a `TypeError` is raised reading `#insort expects a sequence that answers insert, got a tuple`

#### Scenario: A negative lo
- **WHEN** a program runs `Bisect.bisect([1], 1, -1)`
- **THEN** a `ValueError` is raised reading `lo cannot be negative`

#### Scenario: Elements that do not order
- **WHEN** a program runs `Bisect.bisect([1, 2], "a")`
- **THEN** a `TypeError` is raised reading `str does not understand #< with an int`

### Requirement: Any sequence is searched
The `bisect` functions SHALL search any object that answers `at` by position,
and the `insort` functions SHALL insert into any of them that answers `insert`.
The length SHALL be asked for only when `hi` is absent.

#### Scenario: A range
- **WHEN** a program runs `Bisect.bisect(range(0, 100, 10), 35).print()`
- **THEN** it prints `4`

#### Scenario: A program's own sequence
- **WHEN** a class's `__getitem__` answers `i * i`, it writes no `__len__`, and a program runs `Bisect.bisect(Squares(), 50, 0, 100).print()`
- **THEN** it prints `8`

#### Scenario: Inserting into a deque
- **WHEN** a program runs `d = deque([1, 3])`, `Bisect.insort(d, 2)` and `d.print()`
- **THEN** it prints `1 2 3`
