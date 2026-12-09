## MODIFIED Requirements

### Requirement: Refusals
A wrong kind SHALL be refused in POOP's words; a wrong value SHALL raise
`zoneinfo`'s sentence as the mirror.

#### Scenario: A key that is not a str
- **WHEN** a program runs `ZoneInfo(5)`
- **THEN** a `TypeError` is raised reading `ZoneInfo's key must be a str, got an int`

#### Scenario: A text file
- **WHEN** a program runs `ZoneInfo.from_file(Path("a.txt").open())`
- **THEN** a `TypeError` is raised reading `#from_file's file_obj must be a file opened as bytes, as in Path("UTC").open("rb"), got a file opened as text`

## ADDED Requirements

### Requirement: InvalidTZPathWarning is a RuntimeWarning on ZoneInfo
`ZoneInfo.InvalidTZPathWarning` SHALL be the mirror of
`zoneinfo.InvalidTZPathWarning`, under `RuntimeWarning`, which `Warnings`
filters and records.

#### Scenario: Its parent
- **WHEN** a program runs `ZoneInfo.InvalidTZPathWarning.superclass().print()`
- **THEN** it prints `RuntimeWarning`
