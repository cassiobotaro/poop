# contextvars-type Specification

## Purpose

`Contextvars`, the injected class that mirrors Python's `contextvars` module: what it answers and what it refuses.

## Requirements

### Requirement: Contextvars is reachable and has no instances
`Contextvars` SHALL be in scope in every program with no import, SHALL answer
`Contextvars` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Contextvars.name().print()`
- **THEN** it prints `Contextvars`

#### Scenario: Instantiating it
- **WHEN** a program runs `Contextvars()`
- **THEN** a `TypeError` is raised reading `Contextvars has no instances — send its functions to the class, as in Contextvars.ContextVar("user")`

### Requirement: A variable holds a value per context
`Contextvars.ContextVar` SHALL build a variable whose `get`, `set` and
`reset` answer as Python's, and `With` SHALL reset the variable when it
leaves the `Token` that `set` answered.

#### Scenario: A token entered by With
- **WHEN** a program runs `user = Contextvars.ContextVar("user", default="nobody")`, `With(lambda: user.set("ana")).do(lambda _: user.get().print())` and `user.get().print()`
- **THEN** it prints `ana` then `nobody`

#### Scenario: A variable with no value
- **WHEN** a program runs `Contextvars.ContextVar("x").get()`
- **THEN** a `LookupError` is raised reading `<ContextVar name='x'> has no value in this context and no default`

### Requirement: A context runs a block and is read as a mapping
`Contextvars.copy_context` SHALL answer a `Context` whose `run` sends a block
in it, read with `Dict`'s spelling and listing only the program's variables.

#### Scenario: What a block sets stays in its context
- **WHEN** a program with `user` as above runs `ctx = Contextvars.copy_context()`, `ctx.run(lambda: user.set("bia"))`, `ctx.at(user).print()` and `user.get().print()`
- **THEN** it prints `bia` then `nobody`

#### Scenario: Each task runs in a copy
- **WHEN** two tasks gathered by `Async.gather` each set `user` to their own name, sleep, and print `user.get()`
- **THEN** each prints its own name

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int name
- **WHEN** a program runs `Contextvars.ContextVar(1)`
- **THEN** a `TypeError` is raised reading `#ContextVar's name must be a str, got an int`
