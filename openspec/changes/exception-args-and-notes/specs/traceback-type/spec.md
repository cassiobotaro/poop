## ADDED Requirements

### Requirement: A formatted error lists its notes
`Traceback`'s messages SHALL list each note of an error, and of each error in
its chain, on lines of its own under that error's sentence.

#### Scenario: A note
- **WHEN** a program sends `add_note("n")` to `e = ValueError("x")` and runs `Traceback.format_exception(e).repr().print()`
- **THEN** it prints `['ValueError: x\n', 'n\n']`
