# timeit-type Specification

## Purpose

Timeit, the injected class mirroring Python's timeit module.

## Requirements

### Requirement: Timeit is reachable and has no instances
`Timeit` SHALL be in scope in every program with no import, SHALL answer
`Timeit` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Timeit.name().print()`
- **THEN** it prints `Timeit`

#### Scenario: Instantiating it
- **WHEN** a program runs `Timeit()`
- **THEN** a `TypeError` is raised reading `Timeit has no instances — send its names to the class, as in Timeit.timeit(lambda: 2 ** 10, number=1000)`

### Requirement: Timeit times a block
`Timeit.timeit`, `Timeit.repeat` and a `Timeit.Timer` SHALL run a block
`number` times and answer the seconds the clock measured.

#### Scenario: The block runs number times
- **WHEN** a program runs `Timeit.timeit(lambda: runs.append(1), number=7)`
- **THEN** `runs` holds seven items and the answer is a `float`

#### Scenario: A clock the program passes
- **WHEN** a program times a block with a `timer` block that answers 1, then 2
- **THEN** the answer is `1.0`

#### Scenario: Repeat
- **WHEN** a program runs `Timeit.repeat(lambda: 0, repeat=3, number=4)`
- **THEN** the answer is a `list` of three `float`s

### Requirement: Code in a string is refused
`Timeit` SHALL refuse a `stmt` or a `setup` that is not a block, and a
`globals` that is not none.

#### Scenario: A string statement
- **WHEN** a program runs `Timeit.timeit("2 ** 10")`
- **THEN** a `TypeError` is raised reading `#timeit expects a block as its stmt, got a str — write .timeit(lambda: …)`

#### Scenario: Globals
- **WHEN** a program runs `Timeit.timeit(lambda: 0, globals={})`
- **THEN** a `TypeError` is raised reading `#timeit's globals must be none — a block already sees its names`
