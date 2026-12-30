# glob-type Specification

## Purpose

`Glob`, the injected class that mirrors Python's `glob` module: its
functions as class-side messages, the disk they read, what each answers, and
what each refuses.

## Requirements

### Requirement: Glob is reachable and has no instances
`Glob` SHALL be in scope in every program with no import, SHALL answer `Glob`
to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Glob.name().print()`
- **THEN** it prints `Glob`

#### Scenario: Instantiating it
- **WHEN** a program runs `Glob()`
- **THEN** a `TypeError` is raised reading `Glob has no instances — send its functions to the class, as in Glob.glob("*.txt")`

#### Scenario: Shadowing it
- **WHEN** a program contains `Glob = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every glob function is a message of Glob
`Glob` SHALL answer every name in Python 3.15's `glob.__all__` as a message
under the same name and parameters, reading the disk as
`Path` does and answering what `glob` answers as a POOP value.

#### Scenario: Matching in the current directory
- **WHEN** the current directory holds `a.py` and `b.txt`, and a program runs `Glob.glob("*.py").repr().print()`
- **THEN** it prints `['a.py']`

#### Scenario: Matching recursively under a root
- **WHEN** `src/c.py` and `src/pkg/d.py` exist, and a program runs `Glob.glob("**/*.py", root_dir=Path("src"), recursive=True).sorted().repr().print()`
- **THEN** it prints `['c.py', 'pkg/d.py']`

#### Scenario: Iterating lazily
- **WHEN** the current directory holds `b.txt`, and a program runs `Glob.iglob("*.txt").next().print()`
- **THEN** it prints `b.txt`

#### Scenario: Escaping a name
- **WHEN** a program runs `Glob.escape("x[1].py").print()`
- **THEN** it prints `x[[]1].py`

#### Scenario: Translating to a regular expression
- **WHEN** a program runs `Re.match(Glob.translate("src/*.py"), "src/c.py").is_none().print()`
- **THEN** it prints `False`

#### Scenario: Under a directory's descriptor
- **WHEN** `src` holds `c.py` and a program runs `Glob.glob("*.py", dir_fd=Os.open("src", Os.O_RDONLY)).repr().print()`
- **THEN** it prints `['c.py']`

### Requirement: A wrong kind is refused in POOP's words
`Glob` SHALL refuse a pattern that is not a `str` or a `bytes`, a `root_dir`
that is not a `str`, a `bytes` or a path, and a `bytes` to `translate`, with a
`TypeError` naming the message.

#### Scenario: A path as the pattern
- **WHEN** a program runs `Glob.glob(Path("*.py"))`
- **THEN** a `TypeError` is raised reading `#glob's pattern must be a str or a bytes, got a Path`

#### Scenario: A number as the root
- **WHEN** a program runs `Glob.glob("*", root_dir=1)`
- **THEN** a `TypeError` is raised reading `#glob's root_dir must be a str, a bytes or a path, got an int`

#### Scenario: Bytes to translate
- **WHEN** a program runs `Glob.translate(b"*")`
- **THEN** a `TypeError` is raised reading `#translate's pattern must be a str, got a bytes`
