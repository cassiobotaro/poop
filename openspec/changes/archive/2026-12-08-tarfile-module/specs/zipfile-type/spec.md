## ADDED Requirements

### Requirement: A ZipInfo's fields are assigned as Python's are
A `ZipInfo`'s fields and a `ZipFile`'s `comment` SHALL be assignable, and an
assignment of the wrong kind SHALL be refused as a `TypeError` naming the
field.

#### Scenario: Setting a date
- **WHEN** a program runs `info = Zipfile.ZipInfo("a.txt")`, then `info.date_time = [2024, 1, 2, 3, 4, 6]` and `info.date_time.at(0).print()`
- **THEN** it prints `2024`

#### Scenario: A field of the wrong kind
- **WHEN** a program runs `Zipfile.ZipInfo("a.txt").comment = "x"`
- **THEN** a `TypeError` is raised reading `#ZipInfo's comment expects bytes, got a str`
