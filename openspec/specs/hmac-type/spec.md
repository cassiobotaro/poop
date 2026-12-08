# hmac-type Specification

## Purpose

`Hmac`, the injected class that mirrors Python's `hmac` module: its
functions as class-side messages, its constants as attributes, and the
`HMAC` type it answers.

## Requirements
### Requirement: Hmac is reachable and has no instances
`Hmac` SHALL be in scope in every program with no import, SHALL answer
`Hmac` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Hmac.name().print()`
- **THEN** it prints `Hmac`

#### Scenario: Instantiating it
- **WHEN** a program runs `Hmac()`
- **THEN** a `TypeError` is raised reading `Hmac has no instances — send its functions to the class, as in Hmac.new(b"key", b"msg", "sha256")`

### Requirement: Every public name of hmac is on Hmac
`Hmac` SHALL answer every public name of Python 3.15's `hmac` module, with
the same parameters. `new` and `HMAC` SHALL answer an `HMAC`, which answers
`update`, `digest`, `hexdigest` and `copy`, and `name`, `digest_size`,
`block_size` and `blocksize` as read-only attributes.

#### Scenario: A MAC
- **WHEN** a program runs `Hmac.new(b"key", b"msg", "sha256").hexdigest().print()`
- **THEN** it prints what Python's `hmac.new(b"key", b"msg", "sha256").hexdigest()` answers

#### Scenario: A comparison
- **WHEN** a program runs `Hmac.compare_digest(b"abc", b"abc").print()`
- **THEN** it prints `True`

### Requirement: The digest is a name or one of Hashlib's constructors
`digestmod`, and `digest`'s `digest`, SHALL take a `str` or one of
`Hashlib`'s constructors, and SHALL refuse anything else naming the message.

#### Scenario: A constructor
- **WHEN** a program runs `Hmac.new(b"key", b"msg", Hashlib.sha256).name.print()`
- **THEN** it prints `hmac-sha256`

#### Scenario: A block
- **WHEN** a program runs `Hmac.new(b"key", b"msg", lambda: 1)`
- **THEN** a `TypeError` is raised reading `#new's digestmod must be a str or one of Hashlib's constructors, got a block`

#### Scenario: No digest
- **WHEN** a program runs `Hmac.new(b"key", b"msg")`
- **THEN** a `TypeError` is raised reading `#new's digestmod is required — as in Hmac.new(b"key", b"msg", "sha256")`

### Requirement: A wrong kind is refused in POOP's words
A key that is not a `bytes` or a `bytearray`, and a message that is not
bytes-like, SHALL be refused naming the message and the parameter.

#### Scenario: A str key
- **WHEN** a program runs `Hmac.new("key", b"msg", "sha256")`
- **THEN** a `TypeError` is raised reading `#new's key must be a bytes or a bytearray, got a str`
