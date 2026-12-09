# linecache-type Specification

## Purpose

Linecache, the injected class mirroring Python's linecache module, which answers one line of a file it reads once.

## Requirements

### Requirement: Linecache is reachable and has no instances
`Linecache` SHALL be in scope in every program with no import, SHALL answer
`Linecache` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Linecache.name().print()`
- **THEN** it prints `Linecache`

#### Scenario: Instantiating it
- **WHEN** a program runs `Linecache()`
- **THEN** a `TypeError` is raised reading `Linecache has no instances — send its functions to the class, as in Linecache.getline("notes.txt", 1)`

### Requirement: A line is read as linecache reads it
`getline` SHALL answer the line Python's answers, newline included, as a
`str`, and the empty `str` for a line or a file that is not there.

#### Scenario: The second line
- **WHEN** a file `notes.txt` holds `one`, `two` and `three` on three lines and a program runs `Linecache.getline("notes.txt", 2).strip().print()`
- **THEN** it prints `two`

#### Scenario: A line past the end
- **WHEN** the same program runs `Linecache.getline("notes.txt", 9).len().print()`
- **THEN** it prints `0`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int for a file
- **WHEN** a program runs `Linecache.getline(5, 1)`
- **THEN** a `TypeError` is raised reading `#getline expects a str or a path, got an int`
