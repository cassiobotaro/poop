# shlex-type Specification

## Purpose

`Shlex`, the injected class that mirrors Python's `shlex` module: its three
functions as class-side messages, what each answers and what each refuses.

## Requirements

### Requirement: Shlex is reachable and has no instances
`Shlex` SHALL be in scope in every program with no import, SHALL answer
`Shlex` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Shlex.name().print()`
- **THEN** it prints `Shlex`

#### Scenario: Instantiating it
- **WHEN** a program runs `Shlex()`
- **THEN** a `TypeError` is raised reading `Shlex has no instances — send its functions to the class, as in Shlex.split("cp 'my file' dest")`

#### Scenario: Shadowing it
- **WHEN** a program contains `Shlex = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every shlex function is a message of Shlex
`Shlex` SHALL answer every function in Python 3.15's `shlex.__all__`, under
the same name and parameters, answering the value `shlex` answers as a POOP
value. The `shlex` class SHALL be left out.

#### Scenario: Splitting a command line
- **WHEN** a program runs `Shlex.split("cp 'my file.txt' backup/").repr().print()`
- **THEN** it prints `['cp', 'my file.txt', 'backup/']`

#### Scenario: Quoting a word
- **WHEN** a program runs `Shlex.quote("my file").print()`
- **THEN** it prints `'my file'`

#### Scenario: Joining words
- **WHEN** a program runs `Shlex.join(["ls", "-l", "my dir"]).print()`
- **THEN** it prints `ls -l 'my dir'`

### Requirement: A refusal names the message
`Shlex` SHALL refuse an argument of the wrong kind with a `TypeError` that
names the message and the argument, and SHALL keep `shlex`'s sentence for a
text it cannot read.

#### Scenario: A text that is not a str
- **WHEN** a program runs `Shlex.split(None)`
- **THEN** a `TypeError` is raised reading `#split expects a str, got a NoneType`

#### Scenario: A word that is not a str
- **WHEN** a program runs `Shlex.join(["a", 1])`
- **THEN** a `TypeError` is raised reading `#join's split_command must hold strs, got an int`

#### Scenario: An unclosed quote
- **WHEN** a program runs `Shlex.split("a 'b")`
- **THEN** a `ValueError` is raised reading `No closing quotation`
