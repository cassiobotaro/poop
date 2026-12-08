# pickle-type Specification

## Purpose

`Pickle`, the injected class that mirrors Python's `pickle` module, held to POOP's values and the program's own classes: what it answers and what it refuses.

## Requirements

### Requirement: Pickle is reachable and has no instances
`Pickle` SHALL be in scope in every program with no import, SHALL answer
`Pickle` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Pickle.name().print()`
- **THEN** it prints `Pickle`

#### Scenario: Instantiating it
- **WHEN** a program runs `Pickle()`
- **THEN** a `TypeError` is raised reading `Pickle has no instances — send its functions to the class, as in Pickle.dumps(xs)`

### Requirement: Values and program instances round-trip
`Pickle.loads` SHALL rebuild what `Pickle.dumps` wrote: POOP's values, with
cycles and shared parts kept, and instances of the program's own classes.

#### Scenario: A program instance
- **WHEN** a program defining `class Point(object)` with `x` and `y` runs `Pickle.loads(Pickle.dumps(Point(1, 2))).x.print()`
- **THEN** it prints `1`

#### Scenario: A list holding itself
- **WHEN** a program runs `xs = [1]`, `xs.append(xs)` and `ys = Pickle.loads(Pickle.dumps(xs))`, then `ys.at(1).is_identical(ys).print()`
- **THEN** it prints `True`

### Requirement: Loading refuses every other class
`Pickle.loads` SHALL refuse any class the data names that is neither a native
POOP's values are written as nor a class of the running program.

#### Scenario: os.system
- **WHEN** a program runs `Pickle.loads(b"cos\nsystem\n.")`
- **THEN** a `Pickle.UnpicklingError` is raised reading `refused to load os.system — only POOP's values and the program's own classes are loaded`

### Requirement: Dumping refuses what is no POOP value
`Pickle.dumps` SHALL refuse a value that no POOP type twins.

#### Scenario: A block
- **WHEN** a program runs `Pickle.dumps(lambda: 1)`
- **THEN** a `Pickle.PicklingError` is raised reading `cannot pickle a block — only POOP's values and the program's own classes are pickled`
