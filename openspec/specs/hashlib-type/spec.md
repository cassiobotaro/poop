# hashlib-type Specification

## Purpose

`Hashlib`, the injected class that mirrors Python's `hashlib` module: its
constructors and functions as class-side messages, its algorithm sets as
attributes, and the `HASH`, `HASHXOF`, `blake2b` and `blake2s` types it
answers.

## Requirements

### Requirement: Hashlib is reachable and has no instances
`Hashlib` SHALL be in scope in every program with no import, SHALL answer
`Hashlib` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Hashlib.name().print()`
- **THEN** it prints `Hashlib`

#### Scenario: Instantiating it
- **WHEN** a program runs `Hashlib()`
- **THEN** a `TypeError` is raised reading `Hashlib has no instances — send its functions to the class, as in Hashlib.sha256(b"poop")`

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

### Requirement: Hash objects answer Python's hash methods
A hash object SHALL be a `HASH`, a `HASHXOF`, a `blake2b` or a `blake2s`, and
SHALL answer the messages `update`, `digest`, `hexdigest` and `copy` and the
read-only attributes `name`, `digest_size` and `block_size`. A `HASHXOF`'s
`digest` and `hexdigest` SHALL take a length. `blake2b` and `blake2s` SHALL be
constructible with BLAKE2's parameters and SHALL carry their size constants as
attributes.

#### Scenario: update answers none
- **WHEN** a program runs `h = Hashlib.sha256(b"po")`, `h.update(b"op").print()`, `(h.hexdigest() == Hashlib.sha256(b"poop").hexdigest()).print()`
- **THEN** it prints `None` and `True`

#### Scenario: A data attribute
- **WHEN** a program runs `Hashlib.sha256().digest_size.print()`
- **THEN** it prints `32`

#### Scenario: A SHAKE digest
- **WHEN** a program runs `Hashlib.shake_128(b"x").hexdigest(4).print()`
- **THEN** it prints `e472c5e3`

#### Scenario: BLAKE2 parameters
- **WHEN** a program runs `Hashlib.blake2b(b"x", digest_size=8).hexdigest().print()`
- **THEN** it prints `4adf4367f96e584f`

#### Scenario: Class names
- **WHEN** a program runs `Hashlib.sha256().class_name().print()`
- **THEN** it prints `HASH`

### Requirement: Refusals
A wrong kind of argument SHALL be refused in POOP's words, and a wrong value
SHALL raise `hashlib`'s sentence as the mirror of the exception it raises.

#### Scenario: A str to hash
- **WHEN** a program runs `Hashlib.sha256("poop")`
- **THEN** a `TypeError` is raised reading `#sha256's data must be a bytes-like object, got a str`

#### Scenario: An unknown algorithm
- **WHEN** a program runs `Hashlib.new("nope")`
- **THEN** a `ValueError` is raised reading `unsupported hash algorithm nope`
