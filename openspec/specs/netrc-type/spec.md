# netrc-type Specification

## Purpose

`Netrc`, the injected class that mirrors Python's `netrc` module: what it answers and what it refuses.

## Requirements

### Requirement: Netrc is reachable and has no instances
`Netrc` SHALL be in scope in every program with no import, SHALL answer
`Netrc` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Netrc.name().print()`
- **THEN** it prints `Netrc`

#### Scenario: Instantiating it
- **WHEN** a program runs `Netrc()`
- **THEN** a `TypeError` is raised reading `Netrc has no instances — send its functions to the class, as in Netrc.netrc().authenticators("example.com")`

### Requirement: A file is read as netrc reads it
`Netrc.netrc` SHALL read a `.netrc` file named by a `str` or a `Path`, or
`~/.netrc` when none is named, and `authenticators` SHALL answer what
Python's answers, reading `hosts` as the program left it.

#### Scenario: A machine's entry
- **WHEN** a file `creds` holds `machine a login b password c` and a program runs `Netrc.netrc("creds").authenticators("a").at(2).print()`
- **THEN** it prints `c`

#### Scenario: No entry and no default
- **WHEN** a program runs `Netrc.netrc("creds").authenticators("z").print()` over that file
- **THEN** it prints `None`

### Requirement: A malformed file raises NetrcParseError
A syntax error in the file SHALL raise `Netrc.NetrcParseError` with
`netrc`'s sentence, and its `msg`, `filename` and `lineno` SHALL be
attributes.

#### Scenario: A bad token
- **WHEN** a file `bad` holds `machine a login b oops c` on three lines and a program runs `Netrc.netrc("bad")`
- **THEN** a `NetrcParseError` is raised reading `bad follower token 'oops' (bad, line 3)`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int as the file
- **WHEN** a program runs `Netrc.netrc(5)`
- **THEN** a `TypeError` is raised reading `#netrc expects a str or a path, got an int`
