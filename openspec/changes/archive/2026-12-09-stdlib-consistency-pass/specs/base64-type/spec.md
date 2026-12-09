## RENAMED Requirements

- FROM: `### Requirement: Every base64 function but encode and decode is a message of Base64`
- TO: `### Requirement: Every base64 function is a message of Base64`

## MODIFIED Requirements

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
