# poplib-type Specification

## Purpose

`Poplib`, the injected class that mirrors Python's `poplib` module: what it answers and what it refuses.

## Requirements

### Requirement: Poplib is reachable and has no instances
`Poplib` SHALL be in scope in every program with no import, SHALL answer
`Poplib` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Poplib.name().print()`
- **THEN** it prints `Poplib`

#### Scenario: Instantiating it
- **WHEN** a program runs `Poplib()`
- **THEN** a `TypeError` is raised reading `Poplib has no instances — send its functions to the class, as in Poplib.POP3("mail.example.com")`

### Requirement: A session sends POP3 commands as messages
`Poplib.POP3` SHALL connect to the server it names and answer each command
under its Python name, with the server's replies as `bytes`.

#### Scenario: Counting messages
- **WHEN** a program runs `pop = Poplib.POP3(host, port)`, `pop.user("ana")`, `pop.pass_("secret")`, then `pop.stat().print()` against a server holding two messages of 320 bytes
- **THEN** it prints `2 320`

#### Scenario: A refusal from the server
- **WHEN** the server answers `PASS` with `-ERR denied`
- **THEN** `Poplib.error_proto` is raised reading `b'-ERR denied'`

#### Scenario: A wrong kind
- **WHEN** a program runs `pop.retr("x")`
- **THEN** a `TypeError` is raised reading `#retr's which must be an int, got a str`
