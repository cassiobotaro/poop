# tempfile-type Specification

## Purpose

`Tempfile`, the injected class that mirrors Python's `tempfile` module: what it answers and what it refuses.

## Requirements

### Requirement: Tempfile is reachable and has no instances
`Tempfile` SHALL be in scope in every program with no import, SHALL answer
`Tempfile` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Tempfile.name().print()`
- **THEN** it prints `Tempfile`

#### Scenario: Instantiating it
- **WHEN** a program runs `Tempfile()`
- **THEN** a `TypeError` is raised reading `Tempfile has no instances — send its functions to the class, as in Tempfile.TemporaryFile()`

### Requirement: Temporary files and directories are Python's
A temporary file SHALL be a `File`, and a temporary directory SHALL be removed
when its `With` body ends.

#### Scenario: A temporary file
- **WHEN** a program runs `Tempfile.TemporaryFile().class_name().print()`
- **THEN** it prints `File`

#### Scenario: A temporary directory
- **WHEN** a program runs `d = Tempfile.TemporaryDirectory()`, `d.cleanup()` and `Path(d.name).exists().print()`
- **THEN** it prints `False`

### Requirement: mkstemp answers a descriptor and a path
`Tempfile.mkstemp(suffix, prefix, dir, text)` SHALL create a file as Python's
`tempfile.mkstemp` does and answer a `tuple` of its open descriptor, an `int`,
and its path, a `str`.

#### Scenario: A new file
- **WHEN** a program runs `fd, name = Tempfile.mkstemp(".log")`, then `fd.is_instance(int).print()`, `name.endswith(".log").print()` and `Path(name).exists().print()`
- **THEN** it prints `True`, `True` and `True`

### Requirement: A wrong kind is refused
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message and the argument.

#### Scenario: An int as a directory
- **WHEN** a program runs `Tempfile.mkdtemp(dir=5)`
- **THEN** a `TypeError` is raised reading `#mkdtemp's dir must be a str or a path, got an int`
