## MODIFIED Requirements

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
- **THEN** a `TypeError` is raised reading `#storbinary's fp must be a file opened as bytes, got a str`
