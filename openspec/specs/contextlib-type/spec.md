# contextlib-type Specification

## Purpose

`Contextlib`, the injected class that mirrors Python's `contextlib` module: what it answers and what it refuses.

## Requirements

### Requirement: Contextlib is reachable and has no instances
`Contextlib` SHALL be in scope in every program with no import, SHALL answer
`Contextlib` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Contextlib.name().print()`
- **THEN** it prints `Contextlib`

#### Scenario: Instantiating it
- **WHEN** a program runs `Contextlib()`
- **THEN** a `TypeError` is raised reading `Contextlib has no instances — send its functions to the class, as in Contextlib.suppress(KeyError)`

### Requirement: Its managers are entered with With
`suppress`, `closing`, `nullcontext`, `chdir`, `redirect_stdout`,
`redirect_stderr` and `ExitStack` SHALL be entered and exited by `With` as
Python's `with` enters them.

#### Scenario: Dropping a failure
- **WHEN** a program runs `With(lambda: Contextlib.suppress(KeyError)).do(lambda _: {}.at("x")).print()`
- **THEN** it prints `None`

#### Scenario: Unwinding a stack
- **WHEN** a program runs `With(lambda: Contextlib.ExitStack()).do(lambda s: [s.callback(lambda: "b".print()), "a".print()])`
- **THEN** it prints `a`, then `b`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int as an exception class
- **WHEN** a program runs `Contextlib.suppress(5)`
- **THEN** a `TypeError` is raised reading `#suppress expects exception classes, got an int`
