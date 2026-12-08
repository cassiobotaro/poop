# smtplib-type Specification

## Purpose

`Smtplib`, the injected class that mirrors Python's `smtplib` module: what it answers and what it refuses.

## Requirements

### Requirement: Smtplib is reachable and has no instances
`Smtplib` SHALL be in scope in every program with no import, SHALL answer
`Smtplib` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Smtplib.name().print()`
- **THEN** it prints `Smtplib`

#### Scenario: Instantiating it
- **WHEN** a program runs `Smtplib()`
- **THEN** a `TypeError` is raised reading `Smtplib has no instances — send its functions to the class, as in Smtplib.SMTP("mail.example.com")`

### Requirement: A session sends mail as messages
`Smtplib.SMTP` SHALL connect to the server it names and answer each command
under its Python name; a reply SHALL be a `(code, bytes)` tuple.

#### Scenario: Sending to a refused recipient
- **WHEN** a program runs `smtp.sendmail("ana@x.org", ["bo@x.org", "nobody@x.org"], "Subject: hi\n\nhello").print()` against a server that refuses `nobody@x.org` with `550 no such user`
- **THEN** it prints `{'nobody@x.org': (550, b'no such user')}`

#### Scenario: A refused login
- **WHEN** the server answers `AUTH` with `535 denied`
- **THEN** `Smtplib.SMTPAuthenticationError` is raised, whose `smtp_code` is `535`

#### Scenario: A wrong kind
- **WHEN** a program runs `smtp.sendmail("a", "b", 1)`
- **THEN** a `TypeError` is raised reading `#sendmail's msg must be a str or a bytes, got an int`
