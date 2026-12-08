## MODIFIED Requirements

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
