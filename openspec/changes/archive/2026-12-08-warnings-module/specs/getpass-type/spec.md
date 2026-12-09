## ADDED Requirements

### Requirement: GetPassWarning sits under UserWarning
`Getpass.GetPassWarning` SHALL be a subclass of `UserWarning`, as in Python.

#### Scenario: Its parent
- **WHEN** a program runs `Getpass.GetPassWarning.is_subclass(UserWarning).print()`
- **THEN** it prints `True`
