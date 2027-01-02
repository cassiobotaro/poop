# termios-type Specification

## Purpose

`Termios`, the injected class that mirrors Python's `termios`: the attributes of
a terminal, read and set, and the refusals a terminal answers.

## Requirements

### Requirement: Termios is reachable and has no instances
`Termios` SHALL be in scope in every program with no import, SHALL answer every
public name of Python's `termios`, and SHALL refuse to be instantiated.

#### Scenario: Instantiating it
- **WHEN** a program runs `Termios()`
- **THEN** a `TypeError` is raised reading `Termios has no instances — send its functions to the class, as in Termios.tcgetattr(Sys.stdin)`

### Requirement: A terminal's attributes are read and set
`tcgetattr` SHALL answer the `list` of seven Python's answers, a copy, and
`tcsetattr` SHALL set a terminal's from one. A terminal SHALL be a descriptor or
an object that answers `fileno`.

#### Scenario: Turning the echo off
- **WHEN** a program reads the `mode` of a terminal `t`, runs `mode.at_put(3, mode.at(3) & Termios.ECHO.bit_invert())` and `Termios.tcsetattr(t, Termios.TCSANOW, mode)`, and then `(Termios.tcgetattr(t).at(3) & Termios.ECHO).print()`
- **THEN** it prints `0`

#### Scenario: A list of another shape
- **WHEN** a program runs `Termios.tcsetattr(t, 0, [1])`
- **THEN** a `TypeError` is raised reading `#tcsetattr's attributes must be a list of 7, as #tcgetattr answers`

#### Scenario: A wrong kind
- **WHEN** a program runs `Termios.tcgetattr("x")`
- **THEN** a `TypeError` is raised reading `#tcgetattr cannot take a str`

### Requirement: A terminal's refusal is Termios.error
A call the terminal refuses SHALL raise `Termios.error`, which is no `OSError`,
with Python's number and sentence as its `args`.

#### Scenario: No terminal
- **WHEN** a program runs `Termios.tcgetattr(Os.pipe().at(0))`
- **THEN** `Termios.error` is raised, and its `args.at(1)` is `Inappropriate ioctl for device`
