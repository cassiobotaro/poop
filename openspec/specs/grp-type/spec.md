# grp-type Specification

## Purpose

Grp, the injected class mirroring Python's grp module, which answers the system's groups.

## Requirements

### Requirement: Grp is reachable and has no instances
`Grp` SHALL be in scope in every program with no import and SHALL refuse to be
instantiated.

#### Scenario: Instantiating it
- **WHEN** a program runs `Grp()`
- **THEN** a `TypeError` is raised reading `Grp has no instances — send its functions to the class, as in Grp.getgrnam("root")`

### Requirement: A group is found by name or by number
`getgrnam` and `getgrgid` SHALL answer the entry Python's answer, a tuple whose
fields read by name, and `getgrall` SHALL answer a `list` of every one.

#### Scenario: Group 0
- **WHEN** a program runs `Grp.getgrgid(0).gr_gid.print()`
- **THEN** it prints `0`

#### Scenario: Its members
- **WHEN** a program appends `"ana"` to the `gr_mem` of an entry
- **THEN** the entry's `gr_mem` holds `"ana"`

#### Scenario: A wrong kind
- **WHEN** a program runs `Grp.getgrgid("0")`
- **THEN** a `TypeError` is raised reading `#getgrgid cannot take a str`
