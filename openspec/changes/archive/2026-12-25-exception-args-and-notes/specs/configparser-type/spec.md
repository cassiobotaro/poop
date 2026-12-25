## ADDED Requirements

### Requirement: A number read from a missing option names the option
`getint`, `getfloat` and `getboolean` of an option the section does not hold
SHALL raise `Configparser.NoOptionError`, as `get` does.

#### Scenario: getfloat
- **WHEN** a program runs `getfloat("a", "zz")` on a parser whose section `a` is empty
- **THEN** a `NoOptionError` is raised reading `No option 'zz' in section: 'a'`
