# cmd-type Specification

## Purpose

Cmd, the injected class mirroring Python's cmd module, from which a program builds a line-oriented shell.

## Requirements

### Requirement: Cmd is reachable and has no instances
`Cmd` SHALL be in scope in every program with no import, SHALL answer `Cmd`
to `name()`, SHALL hold `Cmd.Cmd`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Cmd.name().print()`
- **THEN** it prints `Cmd`

#### Scenario: Instantiating it
- **WHEN** a program runs `Cmd()`
- **THEN** a `TypeError` is raised reading `Cmd has no instances — subclass its Cmd, as in class Shell(Cmd.Cmd)`

### Requirement: A shell sends each line to the program's do method
`cmdloop` SHALL read lines until a command answers a true value, sending the
rest of each line, as a `str`, to the `do_` method its first word names.

#### Scenario: A command and the end
- **WHEN** a subclass of `Cmd.Cmd` with `prompt = "> "`, `use_rawinput = False`, a `do_greet` that writes `Hello, ` and its argument, and a `do_bye` that answers `True`, reads `greet Ana`, `bye` and `greet Bia` from an `Io.StringIO`
- **THEN** it writes `> Hello, Ana!` and `> ` and stops before `greet Bia`

#### Scenario: An unknown command
- **WHEN** the same shell reads `dance`
- **THEN** it writes `*** Unknown syntax: dance`

#### Scenario: Help from a docstring
- **WHEN** the same shell reads `help greet` and `do_greet`'s docstring is `Greet someone: greet NAME.`
- **THEN** it writes `Greet someone: greet NAME.`

### Requirement: The hooks a program overrides are sent to it
`onecmd`, `emptyline`, `default`, `precmd`, `postcmd`, `preloop`, `postloop`,
`completedefault` and `do_help` SHALL be sent to the program's instance when
its class defines them, and `super()` SHALL reach Python's.

#### Scenario: default
- **WHEN** a shell whose `default` prints `what is ` and the line reads `dance`
- **THEN** it prints `what is dance`

### Requirement: A wrong kind is refused in POOP's words
A file argument SHALL be a file opened as text or none.

#### Scenario: A number as stdin
- **WHEN** a program runs `Cmd.Cmd(stdin=1)`
- **THEN** a `TypeError` is raised reading `#Cmd's stdin must be a file opened as text or none, got an int`
