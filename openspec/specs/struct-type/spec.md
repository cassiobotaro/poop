# struct-type Specification

## Purpose

`Struct`, the injected type that is Python's `struct.Struct` and carries the
`struct` module on its class side: a compiled format's methods and attribute,
the module's functions with the format first, `Struct.error`, and the
refusals.

## Requirements

### Requirement: Struct is reachable and compiles a format
`Struct` SHALL be in scope in every program with no import, SHALL answer
`Struct` to `name()`, and SHALL build a compiled format from a `str` or a
`bytes`.

#### Scenario: Its name
- **WHEN** a program runs `Struct.name().print()`
- **THEN** it prints `Struct`

#### Scenario: A compiled format
- **WHEN** a program runs `Struct(">IH").print()`
- **THEN** it prints `Struct('>IH')`

#### Scenario: Shadowing it
- **WHEN** a program contains `Struct = 1`
- **THEN** validation fails as it does for `Math = 1`

#### Scenario: A format of the wrong kind
- **WHEN** a program runs `Struct(5)`
- **THEN** a `TypeError` is raised reading `#Struct expects a format as a str or a bytes, got an int`

### Requirement: A Struct answers Python's methods and attributes
A `Struct` SHALL answer every public member of Python 3.15's `struct.Struct`:
`pack`, `unpack`, `pack_into`, `unpack_from` and `iter_unpack` as messages
with Python's parameters, and `size` as a read-only attribute. `format`
SHALL stay `object`'s `format()` builtin, as ADR 115 keeps it.

#### Scenario: Packing
- **WHEN** a program runs `Struct(">IH").pack(1, 2).print()`
- **THEN** it prints `b'\x00\x00\x00\x01\x00\x02'`

#### Scenario: Unpacking
- **WHEN** a program runs `Struct("<?d").unpack(Struct("<?d").pack(True, 1.5)).repr().print()`
- **THEN** it prints `(True, 1.5)`

#### Scenario: The size
- **WHEN** a program runs `Struct(">IH").size.print()`
- **THEN** it prints `6`

#### Scenario: An attribute cannot be assigned
- **WHEN** a program runs `Struct(">I").size = 3`
- **THEN** an `AttributeError` is raised

#### Scenario: Records one at a time
- **WHEN** a program runs `Struct("<B").iter_unpack(b"\x01\x02").map(lambda r: r.at(0)).sum().print()`
- **THEN** it prints `3`

#### Scenario: Writing into a buffer
- **WHEN** a program runs `buf = bytearray(4)`, `Struct("<H").pack_into(buf, 2, 7)` and `buf.print()`
- **THEN** it prints `bytearray(b'\x00\x00\x07\x00')`

### Requirement: The class side is the struct module
`Struct` SHALL answer every function in Python 3.15's `struct.__all__`
(`calcsize`, `pack`, `unpack`, `pack_into`, `unpack_from`, `iter_unpack`)
with the module's parameters, the format first, and SHALL hold `struct.error`
as `Struct.error`.

#### Scenario: Packing through the class
- **WHEN** a program runs `Struct.pack(">I", 7).print()`
- **THEN** it prints `b'\x00\x00\x00\x07'`

#### Scenario: The size of a format
- **WHEN** a program runs `Struct.calcsize("<qd").print()`
- **THEN** it prints `16`

#### Scenario: Unpacking at an offset
- **WHEN** a program runs `Struct.unpack_from("<H", b"\x00\x01\x00", 1).repr().print()`
- **THEN** it prints `(1,)`

#### Scenario: An instance has no calcsize
- **WHEN** a program runs `Struct(">I").calcsize("<I")`
- **THEN** it is refused as a message the instance does not understand

### Requirement: A wrong value raises Struct.error with struct's sentence
A bad format, a buffer of the wrong size or a value out of range SHALL raise
`Struct.error` with the sentence `struct` gives; a buffer of the wrong kind
SHALL be refused in POOP's words.

#### Scenario: A short buffer
- **WHEN** a program runs `Struct.unpack("<I", b"x")`
- **THEN** `Struct.error` is raised reading `unpack requires a buffer of 4 bytes`

#### Scenario: Catching it
- **WHEN** a program runs `Try(lambda: Struct.calcsize("z")).except_(Struct.error, lambda e: e.message().print()).run()`
- **THEN** it prints `bad char in struct format`

#### Scenario: A str as a buffer
- **WHEN** a program runs `Struct.unpack("<I", "abcd")`
- **THEN** a `TypeError` is raised reading `#unpack expects a buffer of bytes, got a str`

#### Scenario: A read-only buffer to write into
- **WHEN** a program runs `Struct.pack_into("<I", b"1234", 0, 1)`
- **THEN** a `TypeError` is raised reading `#pack_into writes into a bytearray or a writable memoryview, got a bytes`
