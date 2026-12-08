# Proposal

## Why

A POOP program that works with IP addresses and networks has no type for
them, and `import ipaddress` is refused (ADR 9). The project owner asked for
the next batch of modules, `ipaddress` among them.

## What Changes

- **`Ipaddress` is injected into every program**, beside the other injected
  classes, and has no instances: `Ipaddress()` answers `Ipaddress has no
  instances — send its functions to the class, as in
  Ipaddress.ip_address("192.0.2.1")`.
- **What the module offers is reached through `Ipaddress`**, under
  `ipaddress`'s names and with its parameters, as ADR 261 lists. A network is
  a collection of its addresses.
- **A wrong kind is refused in POOP's words**, naming the message.
- **`int(...)` converts an address**, as it converts a `UUID`.
- **`import ipaddress` is told where ipaddress is**: `import is forbidden —
  ipaddress is already in scope as Ipaddress, as in
  Ipaddress.ip_address("192.0.2.1")`. Every other import's sentence lists
  `Ipaddress`.
- **New ADR 261.**
- **Docs**: `README.md` (an *Ipaddress* section), `MIGRATION.md` (the import
  row, an `ipaddress` section and an `Ipaddress` reference), `AGENTS.md` (the
  injected names).

## Capabilities

### New Capabilities
- `ipaddress-type`: the injected `Ipaddress` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Ipaddress`, and `import
  ipaddress` names `Ipaddress`.

## Impact

- Code: `poop/types/ipaddress_.py`, `poop/transformers/ipaddress_.py`,
  `poop/transformers/_registry.py`, `poop/transformers/int.py`,
  `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_ipaddress.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`, `tests/test_iterator_protocol.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`,
  `doc/adr/0261-ipaddress-is-an-injected-class-mirroring-the-ipaddress-module.md`.

## Out of scope

- **`IPv4Interface.ipv6_mapped`.** Python's raises `AddressValueError` on
  every interface.
