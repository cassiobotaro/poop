# base64-type Specification

## Purpose

`Base64`, the injected class that mirrors Python's `base64` module: its two
constants as attributes and its functions as class-side messages that take
and answer bytes.

## Requirements

### Requirement: Base64 is reachable and has no instances
`Base64` SHALL be in scope in every program with no import, SHALL answer
`Base64` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Base64.name().print()`
- **THEN** it prints `Base64`

#### Scenario: Instantiating it
- **WHEN** a program runs `Base64()`
- **THEN** a `TypeError` is raised reading `Base64 has no instances — send its functions to the class, as in Base64.b64encode(b"hi")`

#### Scenario: Shadowing it
- **WHEN** a program contains `Base64 = 1`
- **THEN** validation fails as it does for `Try = 1`

### Requirement: The constants are int attributes
`Base64` SHALL answer `MAXLINESIZE` and `MAXBINSIZE` as attributes holding
`base64`'s values as `int`s.

#### Scenario: MAXLINESIZE
- **WHEN** a program runs `Base64.MAXLINESIZE.print()`
- **THEN** it prints `76`

### Requirement: Every base64 function is a message of Base64
`Base64` SHALL answer every function of Python 3.15's `base64.__all__`, under
the same name and parameters. A function over data SHALL answer a POOP
`bytes`; `encode` and `decode` SHALL read one `File` opened as bytes, write
another, and answer `None`.

#### Scenario: Encoding
- **WHEN** a program runs `Base64.b64encode(b"hi").print()`
- **THEN** it prints `b'aGk='`

#### Scenario: Decoding a str
- **WHEN** a program runs `Base64.b64decode("aGk=").print()`
- **THEN** it prints `b'hi'`

#### Scenario: A keyword-only parameter
- **WHEN** a program runs `Base64.urlsafe_b64encode(b"\xfb\xff", padded=False).print()`
- **THEN** it prints `b'-_8'`

#### Scenario: Encoding a file
- **WHEN** a program runs `o = Io.BytesIO()`, `Base64.encode(Io.BytesIO(b"hi"), o)` and `o.getvalue().print()`
- **THEN** it prints `b'aGk=\n'`

#### Scenario: A file of the wrong kind
- **WHEN** a program runs `Base64.encode("a", Io.BytesIO())`
- **THEN** a `TypeError` is raised reading `#encode's input must be a file opened as bytes, got a str`

### Requirement: Refusals
A wrong kind of argument SHALL be refused in POOP's words, and a wrong value
SHALL raise `base64`'s sentence as the mirror of the exception `base64`
raises. A malformed encoding SHALL be catchable as `ValueError`.

#### Scenario: A str to encode
- **WHEN** a program runs `Base64.b64encode("hi")`
- **THEN** a `TypeError` is raised reading `#b64encode's s must be a bytes-like object, got a str`

#### Scenario: A flag that is not a bool
- **WHEN** a program runs `Base64.b64encode(b"hi", padded="yes")`
- **THEN** a `TypeError` is raised reading `#b64encode's padded must be a bool, got a str`

#### Scenario: Bad padding
- **WHEN** a program runs `Try(lambda: Base64.b64decode("abc")).except_(ValueError, lambda e: e.message()).run().print()`
- **THEN** it prints `Incorrect padding`
