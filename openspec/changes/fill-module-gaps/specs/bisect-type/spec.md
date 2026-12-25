## ADDED Requirements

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

## MODIFIED Requirements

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
