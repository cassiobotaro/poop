## MODIFIED Requirements

### Requirement: A wrong argument is refused
A wrong kind SHALL be refused as a `TypeError` in POOP's words; a wrong value
SHALL raise `difflib`'s own `ValueError`.

#### Scenario: Lines that are a str
- **WHEN** a program runs `Difflib.ndiff("a", ["b"])`
- **THEN** a `TypeError` is raised reading `#ndiff expects a as a list of strs, got a str`

#### Scenario: A non-positive n
- **WHEN** a program runs `Difflib.get_close_matches("a", ["a"], 0)`
- **THEN** a `ValueError` is raised reading `n must be > 0: 0`
