# shelve-type Specification

## Purpose

`Shelve`, the injected class that mirrors Python's `shelve` module, written and read by `Pickle`: what it answers and what it refuses.

## Requirements

### Requirement: Shelve is reachable and has no instances
`Shelve` SHALL be in scope in every program with no import, SHALL answer
`Shelve` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Shelve.name().print()`
- **THEN** it prints `Shelve`

#### Scenario: Instantiating it
- **WHEN** a program runs `Shelve()`
- **THEN** a `TypeError` is raised reading `Shelve has no instances — send its functions to the class, as in Shelve.open("cache")`

### Requirement: A shelf keeps POOP values and program instances
`Shelve.open` SHALL answer a `Shelf` read and written with `Dict`'s spelling,
whose values are written and read through `Pickle`.

#### Scenario: A program instance
- **WHEN** a program defining `class Point(object)` with `x` runs `db = Shelve.open("points")`, `db.at_put("p", Point(3))`, `db.close()`, then reopens it and runs `db.at("p").x.print()`
- **THEN** it prints `3`

### Requirement: A shelf refuses a value no POOP type twins
A `Shelf` SHALL refuse to load a value `Pickle.loads` refuses.

#### Scenario: A shelf written by Python with a builtin function
- **WHEN** a program reads a key that Python stored as `print`
- **THEN** a `Pickle.UnpicklingError` is raised reading `cannot load a builtin_function_or_method — only POOP's values and the program's own classes are loaded`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int key
- **WHEN** a program runs `db.at(1)` on an open shelf
- **THEN** a `TypeError` is raised reading `#at's key must be a str, got an int`
