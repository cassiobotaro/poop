# traceback-type Specification

## Purpose

`Traceback`, the injected class that mirrors part of Python's `traceback` module: what it answers and what it refuses.

## Requirements

### Requirement: Traceback is reachable and has no instances
`Traceback` SHALL be in scope in every program with no import, SHALL answer
`Traceback` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Traceback.name().print()`
- **THEN** it prints `Traceback`

#### Scenario: Instantiating it
- **WHEN** a program runs `Traceback()`
- **THEN** a `TypeError` is raised reading `Traceback has no instances — send its functions to the class, as in Traceback.format_exc()`

### Requirement: A caught error is formatted as the uncaught report prints it
`Traceback.format_exc`, `Traceback.format_exception` and `Traceback.print_exc`
SHALL lay out the error as ADR 93's report does: the program's own frames,
outermost first, each quoting its line and underlining the failing send, the
chain first, and the error's sentence last.

#### Scenario: Formatting the error being handled
- **WHEN** a handler of a `ZeroDivisionError` raised two methods deep runs `Traceback.format_exc().print(end="")`
- **THEN** it prints `Traceback (most recent call last):`, one entry per frame of the program from the block that was tried to the method that failed, and `ZeroDivisionError: division by zero`

#### Scenario: One line to an item
- **WHEN** a handler runs `Traceback.format_exception(e)`
- **THEN** it answers a `list` of `str`s, each ending in a newline, that join into what `format_exc` answers

#### Scenario: Printing to standard error
- **WHEN** a handler runs `Traceback.print_exc()`
- **THEN** standard error holds what `format_exc` answers, and standard output nothing

#### Scenario: A limit
- **WHEN** a handler runs `Traceback.format_exc(-1)`
- **THEN** only the innermost frame is listed

#### Scenario: Without the chain
- **WHEN** a handler of an error raised from another runs `Traceback.format_exc(chain=False)`
- **THEN** only the error caught is listed

#### Scenario: Nothing being handled
- **WHEN** a program runs `Traceback.format_exc().print(end="")` outside a handler
- **THEN** it prints `NoneType: None`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int to format
- **WHEN** a program runs `Traceback.format_exception(5)`
- **THEN** a `TypeError` is raised reading `#format_exception's exc must be an error, got an int`

### Requirement: A formatted error lists its notes
`Traceback`'s messages SHALL list each note of an error, and of each error in
its chain, on lines of its own under that error's sentence.

#### Scenario: A note
- **WHEN** a program sends `add_note("n")` to `e = ValueError("x")` and runs `Traceback.format_exception(e).repr().print()`
- **THEN** it prints `['ValueError: x\n', 'n\n']`
