# dbm-type Specification

## Purpose

`Dbm`, the injected class that mirrors Python's `dbm` module: what it answers and what it refuses.

## Requirements

### Requirement: Dbm is reachable and has no instances
`Dbm` SHALL be in scope in every program with no import, SHALL answer
`Dbm` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Dbm.name().print()`
- **THEN** it prints `Dbm`

#### Scenario: Instantiating it
- **WHEN** a program runs `Dbm()`
- **THEN** a `TypeError` is raised reading `Dbm has no instances — send its functions to the class, as in Dbm.open("cache", "c")`

### Requirement: A database is read and written as dbm does
`Dbm.open` SHALL answer a `Database` read with `at` and written with
`at_put`, whose values are `bytes`.

#### Scenario: Storing a value
- **WHEN** a program runs `db = Dbm.open("cache", "c")`, `db.at_put("a", "1")` and `db.at("a").print()`
- **THEN** it prints `b'1'`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message, and `dbm`'s own failures SHALL keep their sentences.

#### Scenario: A missing database
- **WHEN** a program runs `Dbm.open("nope")`
- **THEN** a `Dbm.error` is raised reading `db file doesn't exist; use 'c' or 'n' flag to create a new db`

#### Scenario: An int as a key
- **WHEN** a program runs `db.at(5)`
- **THEN** a `TypeError` is raised reading `#at's key must be a str or bytes, got an int`
