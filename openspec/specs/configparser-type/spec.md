# configparser-type Specification

## Purpose

`Configparser`, the injected class that mirrors Python's `configparser` module: what it answers and what it refuses.

## Requirements

### Requirement: Configparser is reachable and has no instances
`Configparser` SHALL be in scope in every program with no import, SHALL answer
`Configparser` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Configparser.name().print()`
- **THEN** it prints `Configparser`

#### Scenario: Instantiating it
- **WHEN** a program runs `Configparser()`
- **THEN** a `TypeError` is raised reading `Configparser has no instances — send its functions to the class, as in Configparser.ConfigParser()`

### Requirement: A configuration is read and written as configparser does
`Configparser.ConfigParser` SHALL answer a parser with Python's methods, read
as a mapping of sections with `at`, and a section SHALL be a `SectionProxy`
read with `at`.

#### Scenario: Reading a value
- **WHEN** a program runs `c = Configparser.ConfigParser()`, `c.read_string("[db]\nport = 5432\n")` and `c.at("db").at("port").print()`
- **THEN** it prints `5432`

#### Scenario: Reading a number
- **WHEN** the same program runs `c.getint("db", "port").print()`
- **THEN** it prints `5432`, an `int`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message, and `configparser`'s own failures SHALL keep their sentences.

#### Scenario: An int as a value
- **WHEN** a program runs `c.set("db", "port", 5)`
- **THEN** a `TypeError` is raised reading `#set's value must be a str, got an int`

#### Scenario: A missing section
- **WHEN** a program runs `c.get("nope", "x")`
- **THEN** a `Configparser.NoSectionError` is raised reading `No section: 'nope'`

### Requirement: A number read from a missing option names the option
`getint`, `getfloat` and `getboolean` of an option the section does not hold
SHALL raise `Configparser.NoOptionError`, as `get` does.

#### Scenario: getfloat
- **WHEN** a program runs `getfloat("a", "zz")` on a parser whose section `a` is empty
- **THEN** a `NoOptionError` is raised reading `No option 'zz' in section: 'a'`
