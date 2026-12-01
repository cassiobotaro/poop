# int-type Specification

## Purpose
The messages an `Int` answers in POOP, mirroring CPython's `int` message for
message and admitting a `Boolean` wherever CPython admits one.

## Requirements

### Requirement: pow admits a Boolean modulus
`pow(exponent, modulus)` SHALL accept a `Boolean` modulus as the integer it
stands for, as every index-taking message does.

#### Scenario: A True modulus
- **WHEN** a program prints `(2).pow(3, True)`
- **THEN** it prints `0`

#### Scenario: A False modulus is zero
- **WHEN** a program runs `(2).pow(3, False)`
- **THEN** a `ValueError` is raised with the sentence `(2).pow(3, 0)` answers

### Requirement: The decimal digit limit is worded by POOP
An `int` with more decimal digits than CPython's limit SHALL be refused, where
it is written out and where it is read from text, with a sentence that names
the limit and no remedy a program cannot reach.

#### Scenario: Writing out an int past the limit
- **WHEN** a program runs `(10 ** 5000).print()`
- **THEN** a `ValueError` is raised reading `an int of more than 4300 digits cannot be written in decimal — send it #hex`

#### Scenario: Every way of writing it out answers the same
- **WHEN** a program runs `(10 ** 5000).repr()`, `str(10 ** 5000)`, `"{}".format(10 ** 5000)` or `[10 ** 5000].print()`
- **THEN** each raises a `ValueError` reading `an int of more than 4300 digits cannot be written in decimal — send it #hex`

#### Scenario: The hint works
- **WHEN** a program runs `(10 ** 5000).hex().len().print()`
- **THEN** the output is `4155`

#### Scenario: Reading an int from a text past the limit
- **WHEN** a program runs `int("9" * 5000)`
- **THEN** a `ValueError` is raised reading `int reads at most 4300 decimal digits, got 5000`

### Requirement: An invalid text is quoted up to 200 characters
The refusal of a text that is not an `int` SHALL quote at most its first 200
characters, followed by `…` when the text is longer.

#### Scenario: A long invalid text
- **WHEN** a program runs `int("x" * 500)`
- **THEN** a `ValueError` is raised whose sentence is 200 `x` characters in quotes, followed by `… is not a valid int`

#### Scenario: A short invalid text is quoted whole
- **WHEN** a program runs `int("abc")`
- **THEN** a `ValueError` is raised reading `'abc' is not a valid int`
