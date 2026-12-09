# os-type Specification

## Purpose

Os, the injected class mirroring the working directory, a directory's entries, mkdir, remove, rename, environ and os.path of Python's os module.

## Requirements

### Requirement: Os is reachable and has no instances
`Os` SHALL be in scope in every program with no import, SHALL answer `Os` to
`name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Os.name().print()`
- **THEN** it prints `Os`

#### Scenario: Instantiating it
- **WHEN** a program runs `Os()`
- **THEN** a `TypeError` is raised reading `Os has no instances — send its functions to the class, as in Os.getcwd()`

### Requirement: Os holds files and directories, and nothing that runs a process
`Os` SHALL answer `getcwd`, `listdir`, `mkdir`, `remove` and `rename` as `os`
does, taking a `str` or a `Path`, and SHALL answer no other function of `os`.

#### Scenario: A directory's entries
- **WHEN** a program runs `Os.mkdir("d")`, writes `d/a.txt` and runs `Os.listdir("d").repr().print()`
- **THEN** it prints `['a.txt']`

#### Scenario: A missing file
- **WHEN** a program runs `Os.remove("nope.txt")`
- **THEN** a `FileNotFoundError` is raised reading `No such file or directory: 'nope.txt'`

#### Scenario: No system
- **WHEN** a program runs `Os.system("ls")`
- **THEN** an `AttributeError` is raised reading `Os does not understand #system — try :methods to list its messages`

### Requirement: Os.environ is the process's environment
`Os.environ` SHALL be read and written with `Dict`'s spelling, with `str` keys
and values, and a write SHALL change the process's environment.

#### Scenario: Writing and reading a variable
- **WHEN** a program runs `Os.environ.at_put("POOP_X", "1")` and then `Os.environ.at("POOP_X").print()`
- **THEN** it prints `1`

#### Scenario: A missing variable
- **WHEN** a program runs `Os.environ.at("POOP_NONE")` and `POOP_NONE` is not set
- **THEN** a `KeyError` is raised reading `Os.environ has no key 'POOP_NONE'`

#### Scenario: A value that is not a str
- **WHEN** a program runs `Os.environ.at_put("POOP_X", 1)`
- **THEN** a `TypeError` is raised reading `#at_put's value must be a str, got an int`

### Requirement: Os.path is os.path
`Os.path` SHALL answer every name in `posixpath.__all__` but `sameopenfile`,
`samestat`, `commonprefix`, `ALLOW_MISSING` and `ALL_BUT_LAST`, as `os.path`
answers it.

#### Scenario: Joining
- **WHEN** a program runs `Os.path.join("a", "b.txt").print()`
- **THEN** it prints `a/b.txt`

#### Scenario: Splitting an extension
- **WHEN** a program runs `Os.path.splitext("a/b.tar.gz").repr().print()`
- **THEN** it prints `('a/b.tar', '.gz')`
