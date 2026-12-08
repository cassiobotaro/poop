# pprint-type Specification

## Purpose

`Pprint`, the injected class that mirrors Python's `pprint` module: its
functions as class-side messages, its `PrettyPrinter` type, how a POOP value
is laid out and what each refuses.

## Requirements

### Requirement: Pprint is reachable and has no instances
`Pprint` SHALL be in scope in every program with no import, SHALL answer
`Pprint` to `name()`, SHALL refuse to be instantiated, and SHALL hold
`PrettyPrinter` as an attribute.

#### Scenario: Its name
- **WHEN** a program runs `Pprint.name().print()`
- **THEN** it prints `Pprint`

#### Scenario: Instantiating it
- **WHEN** a program runs `Pprint()`
- **THEN** a `TypeError` is raised reading `Pprint has no instances — send its functions to the class, as in Pprint.pprint(data, width=40)`

#### Scenario: Shadowing it
- **WHEN** a program contains `Pprint = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every pprint function lays out a POOP value as repr shows it
`Pprint` SHALL answer every function in Python 3.15's `pprint.__all__`, with
the same parameters, laying out each element as `x.repr()` shows it.

#### Scenario: A narrow layout
- **WHEN** a program runs `Pprint.pformat([1, 2, 3], width=5).print()`
- **THEN** it prints `[1,`, ` 2,` and ` 3]` on three lines

#### Scenario: A POOP object inside
- **WHEN** a program runs `Pprint.pprint([Object(), range(3)])`
- **THEN** it prints `[<object>, range(0, 3)]`

#### Scenario: A list that holds itself
- **WHEN** a program runs `xs = [1]`, `xs.append(xs)`, `Pprint.pprint(xs)`
- **THEN** it prints `[1, [...]]`

#### Scenario: Recursion is reported
- **WHEN** a program runs `xs = [1]`, `xs.append(xs)`, `Pprint.isrecursive(xs).print()`
- **THEN** it prints `True`

### Requirement: PrettyPrinter is a POOP type
`Pprint.PrettyPrinter` SHALL build a printer with its settings fixed that
answers `pprint`, `pformat`, `isreadable` and `isrecursive`.

#### Scenario: A printer
- **WHEN** a program runs `Pprint.PrettyPrinter(width=10).pprint(["alpha", "beta"])`
- **THEN** it prints `['alpha',` and ` 'beta']` on two lines

### Requirement: A refusal names the message
`Pprint` SHALL refuse a setting of the wrong kind or value with a sentence
that names the message, and SHALL refuse a `stream`.

#### Scenario: A width that is not an int
- **WHEN** a program runs `Pprint.pformat(1, width="x")`
- **THEN** a `TypeError` is raised reading `#pformat's width must be an int, got a str`

#### Scenario: A negative indent
- **WHEN** a program runs `Pprint.pformat(1, indent=-1)`
- **THEN** a `ValueError` is raised reading `#pformat's indent must be >= 0`

#### Scenario: A stream
- **WHEN** a program runs `Pprint.pprint(1, [])`
- **THEN** a `TypeError` is raised reading `#pprint's stream must be none, got a list — it prints to the console, as print does`
