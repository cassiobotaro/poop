# ftplib-type Specification

## Purpose

`Ftplib`, the injected class that mirrors Python's `ftplib` module: what it answers and what it refuses.

## Requirements

### Requirement: Ftplib is reachable and has no instances
`Ftplib` SHALL be in scope in every program with no import, SHALL answer
`Ftplib` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Ftplib.name().print()`
- **THEN** it prints `Ftplib`

#### Scenario: Instantiating it
- **WHEN** a program runs `Ftplib()`
- **THEN** a `TypeError` is raised reading `Ftplib has no instances — send its functions to the class, as in Ftplib.FTP("ftp.example.com")`

### Requirement: A session sends FTP commands as messages
`Ftplib.FTP` SHALL connect to the server it names and answer each command
under its Python name; a transfer SHALL send its callback POOP values.

#### Scenario: Reading a file line by line
- **WHEN** a program runs `ftp.retrlines("RETR a.txt", lambda line: line.upper().print())` against a server whose `a.txt` holds `one` and `two`
- **THEN** it prints `ONE`, then `TWO`, then the reply

#### Scenario: A refused login
- **WHEN** the server answers `PASS` with `530 denied`
- **THEN** `Ftplib.error_perm` is raised reading `530 denied`

#### Scenario: A wrong kind
- **WHEN** a program runs `ftp.storbinary("STOR a", "x")`
- **THEN** a `TypeError` is raised reading `#storbinary's fp must be a File opened as binary, got a str`
