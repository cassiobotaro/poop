# reprlib-type Specification

## Purpose

`Reprlib`, the injected class that mirrors part of Python's `reprlib` module: what it answers and what it refuses.

## Requirements

### Requirement: Reprlib is reachable and has no instances
`Reprlib` SHALL be in scope in every program with no import, SHALL answer
`Reprlib` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Reprlib.name().print()`
- **THEN** it prints `Reprlib`

#### Scenario: Instantiating it
- **WHEN** a program runs `Reprlib()`
- **THEN** a `TypeError` is raised reading `Reprlib has no instances — send its functions to the class, as in Reprlib.repr(xs)`

### Requirement: A value is shortened as reprlib does
`Reprlib.repr` SHALL answer the text Python's answers for the value's twin,
and `Reprlib.Repr` SHALL answer a `Repr` whose limits are attributes.

#### Scenario: A long list
- **WHEN** a program runs `Reprlib.repr(list(range(100))).print()`
- **THEN** it prints `[0, 1, 2, 3, 4, 5, ...]`

#### Scenario: A limit assigned
- **WHEN** a program runs `r = Reprlib.Repr()`, `r.maxlist = 2` and `r.repr([1, 2, 3]).print()`
- **THEN** it prints `[1, 2, ...]`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: A str as a limit
- **WHEN** a program runs `Reprlib.Repr(maxlist="a")`
- **THEN** a `TypeError` is raised reading `#Repr's maxlist must be an int, got a str`

### Requirement: recursive_repr answers a block a class sends its repr method to
`Reprlib.recursive_repr(fillvalue="...")` SHALL answer a block that, sent a
method, answers a block that answers `fillvalue` when the method is called
again on the same object while it runs.

#### Scenario: An object that comes round again
- **WHEN** a class holds `shown = Reprlib.recursive_repr("<loop>")(lambda self: "Loop({})".format(self.shown()))` and a program runs `Loop().shown().print()`
- **THEN** it prints `Loop(<loop>)`

#### Scenario: A fill value of another kind
- **WHEN** a program runs `Reprlib.recursive_repr(5)`
- **THEN** a `TypeError` is raised reading `#recursive_repr's fillvalue must be a str, got an int`
