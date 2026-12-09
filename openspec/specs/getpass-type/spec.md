# getpass-type Specification

## Purpose

`Getpass`, the injected class that mirrors Python's `getpass` module: what it answers and what it refuses.

## Requirements

### Requirement: Getpass is reachable and has no instances
`Getpass` SHALL be in scope in every program with no import, SHALL answer
`Getpass` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Getpass.name().print()`
- **THEN** it prints `Getpass`

#### Scenario: Instantiating it
- **WHEN** a program runs `Getpass()`
- **THEN** a `TypeError` is raised reading `Getpass has no instances — send its functions to the class, as in Getpass.getuser()`

### Requirement: A password is read as getpass reads it
`Getpass.getpass` SHALL answer the line typed, without its newline, as a
`str`, and SHALL write its prompt to the stream it is given.

#### Scenario: Reading without a terminal
- **WHEN** a program whose standard input holds `s3cret` runs `Getpass.getpass().print()` with no terminal
- **THEN** it prints `s3cret`, and standard error holds `Warning: Password input may be echoed.` and the prompt, with no warning naming Python's source

#### Scenario: The end of input
- **WHEN** a program whose standard input is empty runs `Getpass.getpass()`
- **THEN** an `EOFError` is raised reading `there is no more input to read`

### Requirement: The user is named as getpass names it
`Getpass.getuser` SHALL answer the login name as a `str`.

#### Scenario: From the environment
- **WHEN** `LOGNAME` is `ana` and a program runs `Getpass.getuser().print()`
- **THEN** it prints `ana`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int prompt
- **WHEN** a program runs `Getpass.getpass(5)`
- **THEN** a `TypeError` is raised reading `#getpass's prompt must be a str, got an int`

### Requirement: GetPassWarning sits under UserWarning
`Getpass.GetPassWarning` SHALL be a subclass of `UserWarning`, as in Python.

#### Scenario: Its parent
- **WHEN** a program runs `Getpass.GetPassWarning.is_subclass(UserWarning).print()`
- **THEN** it prints `True`
