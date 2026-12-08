# 261. Ipaddress is an injected class mirroring the ipaddress module

Date: 2026-12-08

## Status

Accepted

## Context

A POOP program that reads an address, checks whether it falls in a network or splits a network into subnets has no type for it: `import ipaddress` is refused (ADR 9), and a `str` does not know that `192.0.2.7` is in `192.0.2.0/24`.

`ipaddress` holds three factories (`ip_address`, `ip_network`, `ip_interface`), six classes, two exceptions under `ValueError`, two constants and five functions. Its objects are values: they compare, hash, add an `int` and print as their text. A network is iterable over its addresses and answers `in` and `[i]`, two spellings POOP bans for `includes` and `at` (ADRs 9 and 30). `subnets`, `hosts`, `address_exclude`, `summarize_address_range` and `collapse_addresses` answer iterators.

Python's `IPv4Interface.ipv6_mapped`, which `IPv4Interface` inherits from `IPv4Address`, maps the interface's text with its prefix, and so raises `AddressValueError` on every interface.

## Decision

`Ipaddress` is injected into every program beside the other injected classes. It has no instances.

- `ip_address`, `ip_network(address, strict=True)` and `ip_interface` answer one of the six classes, as Python's do. Each class is also reached by its name, `Ipaddress.IPv4Address` and so on, and built with Python's parameters. An address is given as a `str`, an `int`, a `bytes`, an address, or a `tuple` of an address and a prefix.
- Every attribute of Python's six classes is a read-only attribute (ADR 115) answering a POOP value: `version`, `packed`, `is_private`, `network_address`, `num_addresses`, `with_prefixlen`, `ip`, `network`, and the rest.
- An address compares, orders and hashes as Python's does, adds and subtracts an `int`, and `int(a)` is its integer. `a.format("b")` formats it through Python's format specs. Ordering two versions raises Python's `TypeError`.
- A network is a collection of its addresses: it answers `do`, `map`, `filter`, `sorted` and the rest of the collection protocol, `includes(address)` where Python writes `address in network`, and `at(i)` where Python writes `network[i]`.
- `hosts`, `subnets`, `address_exclude`, `summarize_address_range` and `collapse_addresses` answer an iterator that answers `has_next` (ADR 30). `overlaps`, `subnet_of`, `supernet_of`, `supernet` and `compare_networks` take Python's parameters.
- `AddressValueError` and `NetmaskValueError` are mirrored under `ValueError`, as in Python, and reached as `Ipaddress.AddressValueError` and `Ipaddress.NetmaskValueError`. `ipaddress`'s other refusals are raised as the builtin mirrors, with Python's sentences, which name no construct POOP forbids (ADR 38).
- `v4_int_to_packed`, `v6_int_to_packed` and `get_mixed_type_key` are messages of `Ipaddress`; `IPV4LENGTH` and `IPV6LENGTH` are attributes.

Left out: `IPv4Interface.ipv6_mapped`, which Python's raises on every interface.

A wrong kind is refused in POOP's words, naming the message: `net.includes("10.0.0.1")` answers `#includes's address must be an address or a network, got a str`.

## Consequences

- `import ipaddress` is answered with `import is forbidden — ipaddress is already in scope as Ipaddress, as in Ipaddress.ip_address("192.0.2.1")`. The general sentence lists `Ipaddress`.
- `int(...)` converts an address or an interface, as it converts a `UUID`.
- `tests/test_types/test_ipaddress.py` holds `Ipaddress` to `dir(ipaddress)` and each of the six classes to the attributes of Python's.
