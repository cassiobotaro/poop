# fnmatch-type Specification

## Purpose

`Fnmatch`, the injected class that mirrors Python's `fnmatch` module: its
functions as class-side messages, what each answers, and what each refuses.

## Requirements

### Requirement: Fnmatch is reachable and has no instances
`Fnmatch` SHALL be in scope in every program with no import, SHALL answer
`Fnmatch` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Fnmatch.name().print()`
- **THEN** it prints `Fnmatch`

#### Scenario: Instantiating it
- **WHEN** a program runs `Fnmatch()`
- **THEN** a `TypeError` is raised reading `Fnmatch has no instances — send its functions to the class, as in Fnmatch.fnmatch("poop.py", "*.py")`

#### Scenario: Shadowing it
- **WHEN** a program contains `Fnmatch = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every fnmatch function is a message of Fnmatch
`Fnmatch` SHALL answer every name in Python 3.15's `fnmatch.__all__` as a
message under the same name and parameters, answering what `fnmatch` answers
as a POOP value.

#### Scenario: Matching a name
- **WHEN** a program runs `Fnmatch.fnmatch("poop.py", "*.py").print()`
- **THEN** it prints `True`

#### Scenario: Matching with case
- **WHEN** a program runs `Fnmatch.fnmatchcase("POOP.PY", "*.py").print()`
- **THEN** it prints `False`

#### Scenario: Filtering a list
- **WHEN** a program runs `Fnmatch.filter(["a.py", "b.txt", "c.py"], "*.py").repr().print()`
- **THEN** it prints `['a.py', 'c.py']`

#### Scenario: Filtering out
- **WHEN** a program runs `Fnmatch.filterfalse(["a.py", "b.txt"], "*.py").repr().print()`
- **THEN** it prints `['b.txt']`

#### Scenario: Matching bytes
- **WHEN** a program runs `Fnmatch.filter([b"a.py", b"b"], b"*.py").repr().print()`
- **THEN** it prints `[b'a.py']`

#### Scenario: Translating to a regular expression
- **WHEN** a program runs `Re.match(Fnmatch.translate("*.py"), "x.py").is_none().print()`
- **THEN** it prints `False`

### Requirement: A wrong kind is refused in POOP's words
`Fnmatch` SHALL refuse a name or a pattern that is not a `str` or a `bytes`,
and a `names` that is not a collection, with a `TypeError` naming the message,
and SHALL raise `fnmatch`'s own `TypeError` for a `str` name against a `bytes`
pattern.

#### Scenario: A number as a name
- **WHEN** a program runs `Fnmatch.fnmatch(1, "*")`
- **THEN** a `TypeError` is raised reading `#fnmatch's name must be a str or a bytes, got an int`

#### Scenario: A number as names
- **WHEN** a program runs `Fnmatch.filter(1, "*")`
- **THEN** a `TypeError` is raised reading `#filter expects a collection, got an int`

#### Scenario: Bytes to translate
- **WHEN** a program runs `Fnmatch.translate(b"*")`
- **THEN** a `TypeError` is raised reading `#translate's pattern must be a str, got a bytes`

#### Scenario: Text against a bytes pattern
- **WHEN** a program runs `Fnmatch.fnmatch("a", b"*")`
- **THEN** a `TypeError` is raised reading `cannot use a bytes pattern on a string-like object`
