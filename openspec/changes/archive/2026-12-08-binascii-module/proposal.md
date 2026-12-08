# Proposal

## Why

A POOP program that prints a digest in hexadecimal with a separator, reads
quoted-printable text or computes a CRC-16 has none of them in `Base64` or
`Zlib`, and `import binascii` is refused (ADR 9). The project owner asked for
`binascii` under the rules set for `Math` (ADR 94): the module is an injected
class, its constants are attributes, and a message lives on a POOP type only
when Python has a method of that type behind it. `bytes.hex` and
`bytes.fromhex` already exist; the rest of `binascii` has no method behind it.

## What Changes

- **`Binascii` is injected into every program**, beside the other injected
  classes, and has no instances: `Binascii()` answers `Binascii has no instances —
  send its functions to the class, as in Binascii.hexlify(b"hi")`.
- **What the module offers is reached through `Binascii`**, under `binascii`'s names
  and with its parameters, as ADR 212 lists.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`import binascii` is told where binascii is**: `import is forbidden — binascii is
  already in scope as Binascii, as in Binascii.hexlify(b"hi")`. Every other import's sentence
  lists `Binascii`.
- **New ADR 212.**
- **Docs**: `README.md` (a *Binascii* section), `MIGRATION.md` (the import row,
  a `binascii` section and a `Binascii` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `binascii-type`: the injected `Binascii` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Binascii`, and `import binascii` names
  `Binascii`.

## Impact

- Code: `poop/types/binascii_.py`, `poop/transformers/binascii_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_binascii.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0212-binascii-is-an-injected-class-mirroring-the-binascii-module.md`.

## Out of scope

- Nothing beyond what ADR 212 leaves out.
