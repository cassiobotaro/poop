# urllib-type Specification

## Purpose

`Urllib`, the injected class that mirrors Python's `urllib` package, and
`Urllib.parse`, its `parse` module: the functions, the result named tuples and
their attributes, and what each refuses.

## Requirements

### Requirement: Urllib and Urllib.parse are reachable and have no instances
`Urllib` SHALL be in scope in every program with no import, `Urllib.parse`
SHALL be its attribute, and neither SHALL be instantiated.

#### Scenario: Their names
- **WHEN** a program runs `Urllib.parse.name().print()`
- **THEN** it prints `Urllib.parse`

#### Scenario: Instantiating Urllib.parse
- **WHEN** a program runs `Urllib.parse()`
- **THEN** a `TypeError` is raised reading `Urllib.parse has no instances — send its functions to it, as in Urllib.parse.quote("a b")`

#### Scenario: Shadowing it
- **WHEN** a program contains `Urllib = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every urllib.parse name is on Urllib.parse
`Urllib.parse` SHALL answer every function in Python 3.15's
`urllib.parse.__all__` as a message under the same name and parameters, and
hold every result class as an attribute.

#### Scenario: Quoting
- **WHEN** a program runs `Urllib.parse.quote("a b/c").print()`
- **THEN** it prints `a%20b/c`

#### Scenario: Building a query
- **WHEN** a program runs `Urllib.parse.urlencode({"q": "poop lang", "n": 1}).print()`
- **THEN** it prints `q=poop+lang&n=1`

#### Scenario: Reading a query
- **WHEN** a program runs `Urllib.parse.parse_qs("a=1&a=2").repr().print()`
- **THEN** it prints `{'a': ['1', '2']}`

#### Scenario: Joining
- **WHEN** a program runs `Urllib.parse.urljoin("https://x.org/a/b", "../c").print()`
- **THEN** it prints `https://x.org/c`

### Requirement: A result is a named tuple with Python's attributes
`urlparse`, `urlsplit` and `urldefrag` SHALL answer a POOP named tuple of the
class named as CPython's, whose fields, `username`, `password`, `hostname`
and `port` are attributes, and which answers `geturl`, `encode` or `decode`,
and `replace`.

#### Scenario: A hostname
- **WHEN** a program runs `Urllib.parse.urlparse("https://ana@x.org:8080/a").hostname.print()`
- **THEN** it prints `x.org`

#### Scenario: A port
- **WHEN** a program runs `Urllib.parse.urlsplit("https://x.org:8080/a").port.print()`
- **THEN** it prints `8080`

#### Scenario: Replacing a field
- **WHEN** a program runs `Urllib.parse.urlsplit("https://x.org/a#f").replace(fragment="").geturl().print()`
- **THEN** it prints `https://x.org/a`

### Requirement: Refusals
A wrong kind of argument SHALL be refused in POOP's words, and what
`urllib.parse` refuses SHALL raise the mirror of its exception with its own
sentence.

#### Scenario: A URL that is not text
- **WHEN** a program runs `Urllib.parse.urlparse(1)`
- **THEN** a `TypeError` is raised reading `#urlparse's url must be a str or a bytes, got an int`

#### Scenario: A strict query
- **WHEN** a program runs `Urllib.parse.parse_qs("a", strict_parsing=True)`
- **THEN** a `ValueError` is raised reading `bad query field: 'a'`
