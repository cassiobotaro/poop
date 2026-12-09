## RENAMED Requirements

- FROM: `### Requirement: Every hashlib name but file_digest is on Hashlib`
- TO: `### Requirement: Every hashlib name is on Hashlib`

## MODIFIED Requirements

### Requirement: Every hashlib name is on Hashlib
`Hashlib` SHALL answer every name of Python 3.15's `hashlib.__all__`, with the
same parameters. `algorithms_guaranteed` and `algorithms_available` SHALL be
`frozenset` attributes of `str`. `file_digest` SHALL read a `File` opened as
bytes and take its digest as a name or one of `Hashlib`'s constructors.

#### Scenario: A digest
- **WHEN** a program runs `Hashlib.sha256(b"poop").hexdigest().print()`
- **THEN** it prints `12e90b8e74f20fc0a7274cff9fcbae14592db12292757f1ea0d7503d30799fd2`

#### Scenario: new by name
- **WHEN** a program runs `Hashlib.new("md5", b"a").hexdigest().print()`
- **THEN** it prints `0cc175b9c0f1b6a831c399e269772661`

#### Scenario: The algorithms
- **WHEN** a program runs `Hashlib.algorithms_guaranteed.includes("sha256").print()`
- **THEN** it prints `True`

#### Scenario: A file's digest
- **WHEN** a program runs `Hashlib.file_digest(Io.BytesIO(b"a"), Hashlib.md5).hexdigest().print()`
- **THEN** it prints `0cc175b9c0f1b6a831c399e269772661`

#### Scenario: A digest of another kind
- **WHEN** a program runs `Hashlib.file_digest(Io.BytesIO(b"a"), 5)`
- **THEN** a `TypeError` is raised reading `#file_digest's digest must be a str or one of Hashlib's constructors, got an int`
