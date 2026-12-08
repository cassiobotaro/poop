# argparse-type Specification

## Purpose

`Argparse`, the injected class that mirrors Python's `argparse` module: the
parser and namespace a program builds, what a parse answers, how a usage error
ends the program, and what each refuses.

## Requirements

### Requirement: Argparse is reachable and has no instances
`Argparse` SHALL be in scope in every program with no import and SHALL refuse
to be instantiated.

#### Scenario: Instantiating it
- **WHEN** a program runs `Argparse()`
- **THEN** a `TypeError` is raised reading `Argparse has no instances — build a parser from it, as in Argparse.ArgumentParser(prog="app")`

### Requirement: The module's names are attributes of Argparse
`Argparse` SHALL answer every name in Python 3.15's `argparse.__all__` except
`Action` and `FileType` as an attribute: its classes, exceptions, formatters
and constants.

#### Scenario: A constant
- **WHEN** a program runs `Argparse.ONE_OR_MORE.print()`
- **THEN** it prints `+`

### Requirement: A parser answers a namespace of attributes
`ArgumentParser` SHALL answer `argparse`'s methods under their names and
parameters, and `parse_args` SHALL answer a `Namespace` whose values are
attributes, read and assigned.

#### Scenario: Parsing
- **WHEN** a parser with `name`, `-n/--times` of `type=int` and `--shout` parses `["ana", "-n", "2", "--shout"]`
- **THEN** the namespace prints `Namespace(name='ana', times=2, shout=True)` and `args.times + 1` is `3`

#### Scenario: A block as a type
- **WHEN** an argument has `type=lambda s: int(s) * 2` and `21` is parsed
- **THEN** its value is `42`

### Requirement: A usage error ends the program unless exit_on_error is off
A usage error, `error()` and `--help` SHALL end the program with status 2, 2
and 0 after `argparse`'s text; with `exit_on_error=False` a parse error SHALL
be raised as `Argparse.ArgumentError`.

#### Scenario: A caught parse error
- **WHEN** a parser built with `exit_on_error=False` and an `int` argument `n` parses `["x"]` inside `Try(...).except_(Argparse.ArgumentError, ...)`
- **THEN** the handler receives `argument n: invalid int value: 'x'`

### Requirement: Refusals
A wrong kind of argument SHALL be refused in POOP's words and a wrong value in
`argparse`'s sentence.

#### Scenario: A wrong type
- **WHEN** a program runs `Argparse.ArgumentParser().add_argument("x", type=5)`
- **THEN** a `TypeError` is raised reading `#add_argument's type must be a block or a class, got an int`
