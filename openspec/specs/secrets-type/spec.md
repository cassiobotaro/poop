# secrets-type Specification

## Purpose

`Secrets`, the injected class that mirrors Python's `secrets` module: its
constant as an attribute, its functions as class-side messages, what each
answers and what each refuses.

## Requirements

### Requirement: Secrets is reachable and has no instances
`Secrets` SHALL be in scope in every program with no import, SHALL answer
`Secrets` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Secrets.name().print()`
- **THEN** it prints `Secrets`

#### Scenario: Instantiating it
- **WHEN** a program runs `Secrets()`
- **THEN** a `TypeError` is raised reading `Secrets has no instances — send its functions to the class, as in Secrets.token_hex(16)`

#### Scenario: Shadowing it
- **WHEN** a program contains `Secrets = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every secrets function is a message of Secrets
`Secrets` SHALL answer every function in Python 3.15's `secrets.__all__` but
`SystemRandom`, under the same name and parameters, answering the value
`secrets` answers as a POOP value.

#### Scenario: A hex token
- **WHEN** a program runs `Secrets.token_hex(16).len().print()`
- **THEN** it prints `32`

#### Scenario: A token of bytes
- **WHEN** a program runs `Secrets.token_bytes(8).len().print()`
- **THEN** it prints `8`

#### Scenario: A token for a URL
- **WHEN** a program runs `Secrets.token_urlsafe(16).len().print()`
- **THEN** it prints `22`

#### Scenario: A token of the default size
- **WHEN** a program runs `Secrets.token_bytes().len().print()`
- **THEN** it prints `32`

#### Scenario: A bounded int
- **WHEN** a program runs `Secrets.randbelow(1).print()`
- **THEN** it prints `0`

#### Scenario: Random bits
- **WHEN** a program runs `Secrets.randbits(0).print()`
- **THEN** it prints `0`

#### Scenario: A choice
- **WHEN** a program runs `Secrets.choice(["only"]).print()`
- **THEN** it prints `only`

#### Scenario: Comparing digests
- **WHEN** a program runs `Secrets.compare_digest("abc", "abc").print()`
- **THEN** it prints `True`

### Requirement: DEFAULT_ENTROPY is an attribute
`Secrets.DEFAULT_ENTROPY` SHALL be the `int` `secrets.DEFAULT_ENTROPY` holds.

#### Scenario: Reading it
- **WHEN** a program runs `Secrets.DEFAULT_ENTROPY.print()`
- **THEN** it prints `32`

### Requirement: A wrong argument is refused
A wrong kind of argument SHALL be refused as a `TypeError` in POOP's words,
and a wrong value SHALL raise `ValueError` naming the message and the
argument.

#### Scenario: A size that is not an int
- **WHEN** a program runs `Secrets.token_hex("16")`
- **THEN** a `TypeError` is raised naming `#token_hex`

#### Scenario: A negative size
- **WHEN** a program runs `Secrets.token_hex(-1)`
- **THEN** a `ValueError` is raised reading `#token_hex's nbytes must be non-negative, got -1`

#### Scenario: A bound that is not positive
- **WHEN** a program runs `Secrets.randbelow(0)`
- **THEN** a `ValueError` is raised reading `#randbelow's exclusive_upper_bound must be positive, got 0`

#### Scenario: Mixed digests
- **WHEN** a program runs `Secrets.compare_digest("a", b"a")`
- **THEN** a `TypeError` is raised reading `#compare_digest expects two strs or two bytes, got a str and a bytes`

#### Scenario: A non-ASCII digest
- **WHEN** a program runs `Secrets.compare_digest("é", "é")`
- **THEN** a `TypeError` is raised reading `#compare_digest compares ASCII strs only`

#### Scenario: An empty choice
- **WHEN** a program runs `Secrets.choice([])`
- **THEN** an `IndexError` is raised reading `Cannot choose from an empty sequence`
