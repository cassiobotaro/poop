## ADDED Requirements

### Requirement: A built exception answers args and add_note
An exception instance SHALL answer `args`, an attribute, with a `Tuple` of the
POOP values it was built from, and SHALL let it be assigned any collection.
`add_note(text)` SHALL attach a line to the exception and answer `None`.

#### Scenario: args
- **WHEN** a program runs `ValueError("x", 5).args.repr().print()`
- **THEN** it prints `('x', 5)`

#### Scenario: Assigned
- **WHEN** a program assigns `e.args = [1, 2]` to `e = ValueError("x")` and prints `e.args.repr()`
- **THEN** it prints `(1, 2)`

#### Scenario: Assigned a value that is no collection
- **WHEN** a program runs `ValueError("x").set_attr("args", 5)`
- **THEN** a `TypeError` is raised reading `#args expects a collection, got an int`

#### Scenario: A note that is no str
- **WHEN** a program runs `ValueError("x").add_note(5)`
- **THEN** a `TypeError` is raised reading `#add_note's note must be a str, got an int`

### Requirement: An uncaught error is reported with its notes
The uncaught report SHALL print each note of an error, and of each error in
its chain, on lines of its own under that error's sentence. `message()`,
`print()` and `repr()` SHALL leave notes out.

#### Scenario: Reported
- **WHEN** a program sends `add_note("while reading")` to `e = ValueError("x")` and runs `e.raise_()`
- **THEN** the report ends with `ValueError: x` and then `while reading`

#### Scenario: Printed
- **WHEN** the same program runs `e.print()` instead
- **THEN** it prints `ValueError: x`

### Requirement: with_traceback is refused on the instance
`with_traceback` SHALL be refused on an exception instance with the sentence
the class side answers. The class side SHALL refuse `args` and `add_note` too,
naming the caught error as what answers them.

#### Scenario: with_traceback
- **WHEN** a program reads `ValueError("x").with_traceback`
- **THEN** an `AttributeError` is raised reading `ValueError does not understand #with_traceback — #with_traceback is Python's; POOP does not offer it`

#### Scenario: args asked of the class
- **WHEN** a program reads `ValueError.args`
- **THEN** an `AttributeError` is raised reading `ValueError does not understand #args — #args is Python's; a caught error answers #args`

## REMOVED Requirements

### Requirement: The BaseException natives are refused on the instance
**Reason**: `args` and `add_note` are answered (ADR 328); only
`with_traceback` stays refused, under a requirement of its own.
**Migration**: none; a program that sent either was refused.
