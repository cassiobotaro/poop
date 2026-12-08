# Proposal

## Why

A POOP program cannot read or write a binary record, such as a file header,
a network packet or a fixed-size row: `int.from_bytes` reads one number at a
time, and `import struct` is refused (ADR 9).

The project owner asked for Python's `struct` module under the rules set for
`Math` (ADR 94) and for attributes (ADR 115): constants and Python's
attributes are attributes, and a message lives on a POOP type only when
Python has a method of that type behind it. `Struct` objects are a POOP type
with Python's methods, and bytes in and out are POOP's `bytes`.

## What Changes

- **`Struct` is injected into every program.** It is Python's
  `struct.Struct`: `Struct(">IH")` compiles a format, and an instance answers
  `pack`, `unpack`, `pack_into`, `unpack_from` and `iter_unpack`, with
  `size` as a read-only attribute. `format` stays `object`'s `format()`
  builtin, as ADR 115 keeps it on `memoryview`.
- **Its class side is the `struct` module**: `Struct.calcsize`,
  `Struct.pack`, `Struct.unpack`, `Struct.pack_into`, `Struct.unpack_from`
  and `Struct.iter_unpack` take the format first, as `struct`'s functions do,
  and `Struct.error` is the exception `struct` raises.
- **Bytes are POOP values**: `pack` answers a `bytes`, `unpack` a `tuple` of
  `int`, `float`, `bool` and `bytes`, `iter_unpack` an iterator of tuples
  that answers every collection message. A buffer is a `bytes`, `bytearray`
  or `memoryview`; `pack_into` writes into a `bytearray` or a writable
  `memoryview`.
- **A wrong kind is refused in POOP's words**; a wrong value keeps `struct`'s
  sentence, raised as `Struct.error`.
- **`import struct` is told where struct is**: `import is forbidden — struct
  is already in scope as Struct, as in Struct.pack(">I", 1)`. Every other
  import's sentence lists `Struct`.
- **New ADR 145** (numbers up to 0143 and 0147 are taken or reserved by
  concurrent changes; 0146 is reserved for `array`).
- **Docs**: `README.md` (a *Struct* section), `MIGRATION.md` (the import row,
  a `struct` section and a `Struct` reference), `AGENTS.md` (the injected
  names).

## Capabilities

### New Capabilities
- `struct-type`: the injected `Struct` type, its class side and `Struct.error`.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Struct`, and `import struct`
  names `Struct`.

## Impact

- Code: `poop/types/struct_.py`, `poop/transformers/struct_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_struct.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`, `tests/test_iterator_protocol.py`,
  `tests/test_python_attributes.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0145-*.md`.

## Out of scope

- **Messages on `bytes` or `int`.** `b"..".unpack(">I")` has no Python method
  behind it.
- **`struct._clearcache`**, private in Python.
