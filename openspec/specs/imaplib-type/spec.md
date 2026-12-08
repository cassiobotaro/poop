# imaplib-type Specification

## Purpose

`Imaplib`, the injected class that mirrors Python's `imaplib` module: what it answers and what it refuses.

## Requirements

### Requirement: Imaplib is reachable and has no instances
`Imaplib` SHALL be in scope in every program with no import, SHALL answer
`Imaplib` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Imaplib.name().print()`
- **THEN** it prints `Imaplib`

#### Scenario: Instantiating it
- **WHEN** a program runs `Imaplib()`
- **THEN** a `TypeError` is raised reading `Imaplib has no instances — send its functions to the class, as in Imaplib.IMAP4("mail.example.com")`

### Requirement: A session sends IMAP commands as messages
`Imaplib.IMAP4` SHALL connect to the server it names and answer each command
under its Python name with Python's `(typ, data)` tuple.

#### Scenario: Searching a mailbox
- **WHEN** a program runs `imap.login("ana", "secret")`, `imap.select("INBOX")`, then `imap.search(None, "ALL").print()` against a server holding two messages
- **THEN** it prints `OK [b'1 2']`

#### Scenario: A refused login
- **WHEN** the server answers `LOGIN` with `NO denied`
- **THEN** `Imaplib.IMAP4.error` is raised reading `denied`

#### Scenario: A wrong kind
- **WHEN** a program runs `imap.append("INBOX", None, None, "x")`
- **THEN** a `TypeError` is raised reading `#append's message must be a bytes, got a str`
