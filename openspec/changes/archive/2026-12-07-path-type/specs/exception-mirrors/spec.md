## ADDED Requirements

### Requirement: The OSError classes a file operation raises are mirrored
`FileNotFoundError`, `FileExistsError`, `PermissionError`, `IsADirectoryError`
and `NotADirectoryError` SHALL be names a program can write, each under
`OSError` as in CPython's tree.

#### Scenario: Under OSError
- **WHEN** a program runs `PermissionError.superclass().name().print()`
- **THEN** it prints `OSError`

#### Scenario: Caught by the parent
- **WHEN** a program runs `Try(lambda: Path("nope").unlink()).except_(OSError, lambda e: e.message().print()).run()`
- **THEN** it prints `No such file or directory: 'nope'`
