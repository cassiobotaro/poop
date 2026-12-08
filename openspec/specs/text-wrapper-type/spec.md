# text-wrapper-type Specification

## Purpose

`Textwrap.TextWrapper`, Python's `textwrap.TextWrapper` as a POOP class.

## Requirements

### Requirement: TextWrapper is built from Python's settings
`Textwrap.TextWrapper(...)` SHALL take `textwrap.TextWrapper`'s parameters and
defaults, and SHALL print as `TextWrapper(width=…)` followed by every setting
that differs from Python's default.

#### Scenario: Built with defaults
- **WHEN** a program runs `Textwrap.TextWrapper().print()`
- **THEN** it prints `TextWrapper(width=70)`

#### Scenario: Built with settings
- **WHEN** a program runs `Textwrap.TextWrapper(width=20, max_lines=2).print()`
- **THEN** it prints `TextWrapper(width=20, max_lines=2)`

### Requirement: TextWrapper wraps and fills
`wrap` and `fill` SHALL be messages answering what Python's methods answer,
as a `list` of `str`s and a `str`.

#### Scenario: Wrapping
- **WHEN** a program runs `Textwrap.TextWrapper(width=7).wrap("aaa bbb ccc").repr().print()`
- **THEN** it prints `['aaa bbb', 'ccc']`

#### Scenario: Filling
- **WHEN** a program runs `Textwrap.TextWrapper(width=7).fill("aaa bbb ccc").repr().print()`
- **THEN** it prints `'aaa bbb\nccc'`

### Requirement: A TextWrapper's settings are attributes
Each setting SHALL be an attribute answering its value and SHALL be
assignable, as in Python, the assigned value guarded as the constructor guards
it.

#### Scenario: Reading a setting
- **WHEN** a program runs `Textwrap.TextWrapper(width=30).width.print()`
- **THEN** it prints `30`

#### Scenario: An absent max_lines
- **WHEN** a program runs `Textwrap.TextWrapper().max_lines.print()`
- **THEN** it prints `None`

#### Scenario: Assigning a setting
- **WHEN** a program runs `w = Textwrap.TextWrapper(width=20)`, `w.width = 3` and `w.wrap("aa bb").repr().print()`
- **THEN** it prints `['aa', 'bb']`

#### Scenario: Assigning a wrong kind
- **WHEN** a program runs `w = Textwrap.TextWrapper()` and `w.width = "x"`
- **THEN** a `TypeError` is raised reading `#TextWrapper's width must be an int, got a str`
