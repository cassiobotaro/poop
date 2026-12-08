# filecmp-type Specification

## Purpose

`Filecmp`, the injected class that mirrors Python's `filecmp` module: what it answers and what it refuses.

## Requirements

### Requirement: Filecmp is reachable and has no instances
`Filecmp` SHALL be in scope in every program with no import, SHALL answer
`Filecmp` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Filecmp.name().print()`
- **THEN** it prints `Filecmp`

#### Scenario: Instantiating it
- **WHEN** a program runs `Filecmp()`
- **THEN** a `TypeError` is raised reading `Filecmp has no instances — send its functions to the class, as in Filecmp.cmp("a.txt", "b.txt")`

### Requirement: Files and directories are compared as filecmp does
`Filecmp.cmp` SHALL answer whether two files are alike, and `Filecmp.dircmp`
SHALL answer a comparison whose fields are attributes.

#### Scenario: Two files alike
- **WHEN** a program runs `Filecmp.cmp("a/x.txt", "b/x.txt").print()` over two files that hold the same text
- **THEN** it prints `True`

#### Scenario: A file on one side only
- **WHEN** a program runs `Filecmp.dircmp("a", "b").left_only.repr().print()` and only `a` holds `only.txt`
- **THEN** it prints `['only.txt']`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int as a file
- **WHEN** a program runs `Filecmp.cmp(5, "a")`
- **THEN** a `TypeError` is raised reading `#cmp expects a str or a path, got an int`
