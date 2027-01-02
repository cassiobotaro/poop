## ADDED Requirements

### Requirement: Importing termios names Termios
The validator SHALL refuse an import of `termios`, or of a name from it, with a
sentence that names `Termios`.

#### Scenario: import termios
- **WHEN** a program contains `import termios`
- **THEN** validation fails with `import is forbidden — termios is already in scope as Termios, as in Termios.tcgetattr(Sys.stdin)`

### Requirement: Importing tty names Tty
The validator SHALL refuse an import of `tty`, or of a name from it, with a
sentence that names `Tty`.

#### Scenario: import tty
- **WHEN** a program contains `import tty`
- **THEN** validation fails with `import is forbidden — tty is already in scope as Tty, as in Tty.setcbreak(Sys.stdin)`
