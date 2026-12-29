# pwd-type Specification

## Purpose

Pwd, the injected class mirroring Python's pwd module, which answers the system's users.

## Requirements

### Requirement: Pwd is reachable and has no instances
`Pwd` SHALL be in scope in every program with no import and SHALL refuse to be
instantiated.

#### Scenario: Instantiating it
- **WHEN** a program runs `Pwd()`
- **THEN** a `TypeError` is raised reading `Pwd has no instances — send its functions to the class, as in Pwd.getpwnam("root")`

### Requirement: A user is found by name or by number
`getpwnam` and `getpwuid` SHALL answer the entry Python's answer, a tuple whose
fields read by name, and `getpwall` SHALL answer a `list` of every one.

#### Scenario: root
- **WHEN** a program runs `Pwd.getpwnam("root").pw_uid.print()`
- **THEN** it prints `0`

#### Scenario: A user that is not there
- **WHEN** a program runs `Pwd.getpwnam("no such")`
- **THEN** a `KeyError` is raised

#### Scenario: A wrong kind
- **WHEN** a program runs `Pwd.getpwnam(1)`
- **THEN** a `TypeError` is raised reading `#getpwnam cannot take an int`
