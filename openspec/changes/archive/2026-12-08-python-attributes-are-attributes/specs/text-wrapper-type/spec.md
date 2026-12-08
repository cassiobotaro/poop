## RENAMED Requirements

- FROM: `### Requirement: A TextWrapper's settings are messages fixed at creation`
- TO: `### Requirement: A TextWrapper's settings are attributes`

## MODIFIED Requirements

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
