# tty-type Specification

## Purpose

`Tty`, the injected class that mirrors Python's `tty`: a terminal put in the
modes a program that reads keys asks for.

## Requirements

### Requirement: Tty is reachable and has no instances
`Tty` SHALL be in scope in every program with no import, SHALL answer every
public name of Python's `tty`, those of `termios` among them, and SHALL refuse
to be instantiated.

#### Scenario: Instantiating it
- **WHEN** a program runs `Tty()`
- **THEN** a `TypeError` is raised reading `Tty has no instances — send its functions to the class, as in Tty.setcbreak(Sys.stdin)`

### Requirement: A terminal's mode is changed and can be put back
`setcbreak` and `setraw` SHALL change the terminal and answer the attributes it
had.

#### Scenario: Reading one key
- **WHEN** a program runs `master, t = Os.openpty()`, `Tty.setcbreak(t)`, `Os.write(master, b"k")` and `Os.read(t, 1).print()`
- **THEN** it prints `b'k'`

### Requirement: A mode is changed in place
`cfmakeraw` and `cfmakecbreak` SHALL change the program's own `list` and answer
`None`.

#### Scenario: Making a mode raw
- **WHEN** a program runs `Tty.cfmakeraw(mode)` and `(mode.at(Tty.LFLAG) & Termios.ECHO).print()`
- **THEN** it prints `0`

#### Scenario: A wrong kind
- **WHEN** a program runs `Tty.cfmakeraw(5)`
- **THEN** a `TypeError` is raised reading `#cfmakeraw's mode must be a list, as Termios.tcgetattr answers, got an int`
