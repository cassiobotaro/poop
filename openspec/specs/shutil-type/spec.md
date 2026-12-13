# shutil-type Specification

## Purpose

`Shutil`, the injected class that mirrors Python's `shutil` module: what it answers and what it refuses.

## Requirements

### Requirement: Shutil is reachable and has no instances
`Shutil` SHALL be in scope in every program with no import, SHALL answer
`Shutil` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Shutil.name().print()`
- **THEN** it prints `Shutil`

#### Scenario: Instantiating it
- **WHEN** a program runs `Shutil()`
- **THEN** a `TypeError` is raised reading `Shutil has no instances — send its functions to the class, as in Shutil.copy("a.txt", "b.txt")`

### Requirement: Files and trees are handled as shutil handles them
`Shutil`'s functions SHALL do on the disk what `shutil`'s do, and answer the
destination as the kind of path the program gave.

#### Scenario: Copying a file
- **WHEN** a program runs `Shutil.copy("a.txt", "b.txt").repr().print()` with `a.txt` on the disk
- **THEN** it prints `'b.txt'`

#### Scenario: Copying a tree with patterns left out
- **WHEN** a program runs `Shutil.copytree("tree", "t2", ignore=Shutil.ignore_patterns("*.pyc"))`
- **THEN** `t2` holds every file of `tree` but those ending in `.pyc`

### Requirement: Refusals are POOP's
An argument of the wrong kind SHALL be refused as a `TypeError` naming the
message, and `shutil`'s own failures SHALL be raised as `Shutil.Error`,
`Shutil.SameFileError` or `Shutil.SpecialFileError` with their sentences.

#### Scenario: An int as a path
- **WHEN** a program runs `Shutil.copy(5, "x")`
- **THEN** a `TypeError` is raised reading `#copy expects a str, a bytes or a path, got an int`

#### Scenario: A file copied onto itself
- **WHEN** a program runs `Shutil.copy("a.txt", "a.txt")`
- **THEN** a `Shutil.SameFileError` is raised reading `'a.txt' and 'a.txt' are the same file`
