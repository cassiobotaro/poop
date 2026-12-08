# keyword-type Specification

## Purpose

`Keyword`, the injected class that mirrors Python's `keyword` module: what it answers and what it refuses.

## Requirements

### Requirement: Keyword is reachable and has no instances
`Keyword` SHALL be in scope in every program with no import, SHALL answer
`Keyword` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Keyword.name().print()`
- **THEN** it prints `Keyword`

#### Scenario: Instantiating it
- **WHEN** a program runs `Keyword()`
- **THEN** a `TypeError` is raised reading `Keyword has no instances — send its functions to the class, as in Keyword.iskeyword("class")`

### Requirement: Words are told apart as keyword does
`Keyword.iskeyword` and `Keyword.issoftkeyword` SHALL answer what Python's
answer, as a `bool`, and `Keyword.kwlist` and `Keyword.softkwlist` SHALL hold
Python's lists as `list`s of `str`s.

#### Scenario: A keyword
- **WHEN** a program runs `Keyword.iskeyword("class").print()`
- **THEN** it prints `True`

#### Scenario: A soft keyword
- **WHEN** a program runs `Keyword.issoftkeyword("match").print()`
- **THEN** it prints `True`

#### Scenario: The soft keywords
- **WHEN** a program runs `Keyword.softkwlist.print()`
- **THEN** it prints `_ case lazy match type`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message.

#### Scenario: An int to look up
- **WHEN** a program runs `Keyword.iskeyword(5)`
- **THEN** a `TypeError` is raised reading `#iskeyword expects a str, got an int`
