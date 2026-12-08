# ipaddress-type Specification

## Purpose

`Ipaddress`, the injected class that mirrors Python's `ipaddress` module: its
factories, functions and constants as class-side messages and attributes,
and the six address, network and interface types it answers.

## Requirements

### Requirement: Ipaddress is reachable and has no instances
`Ipaddress` SHALL be in scope in every program with no import, SHALL answer
`Ipaddress` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Ipaddress.name().print()`
- **THEN** it prints `Ipaddress`

#### Scenario: Instantiating it
- **WHEN** a program runs `Ipaddress()`
- **THEN** a `TypeError` is raised reading `Ipaddress has no instances — send its functions to the class, as in Ipaddress.ip_address("192.0.2.1")`

### Requirement: Addresses and networks answer what Python's answer
`Ipaddress`'s factories and classes SHALL answer POOP's wrappers of Python's
objects, whose attributes answer what Python's do; an address SHALL add an
`int` and compare as Python's does.

#### Scenario: An address plus one
- **WHEN** a program runs `(Ipaddress.ip_address("192.0.2.1") + 1).print()`
- **THEN** it prints `192.0.2.2`

#### Scenario: An attribute
- **WHEN** a program runs `Ipaddress.ip_network("192.0.2.0/24").broadcast_address.print()`
- **THEN** it prints `192.0.2.255`

#### Scenario: A bad address
- **WHEN** a program runs `Ipaddress.IPv4Address("300.1.1.1")`
- **THEN** `Ipaddress.AddressValueError` is raised reading `Octet 300 (> 255) not permitted in '300.1.1.1'`

### Requirement: A network is a collection of its addresses
A network SHALL answer the collection protocol over its addresses,
`includes` and `at`, and its iterating messages SHALL answer iterators.

#### Scenario: Membership
- **WHEN** a program runs `Ipaddress.ip_network("192.0.2.0/24").includes(Ipaddress.ip_address("192.0.2.7")).print()`
- **THEN** it prints `True`

#### Scenario: Its hosts
- **WHEN** a program runs `Ipaddress.ip_network("10.0.0.0/30").hosts().do(lambda host: host.print())`
- **THEN** it prints `10.0.0.1`, then `10.0.0.2`

#### Scenario: A wrong kind
- **WHEN** a program runs `Ipaddress.ip_network("10.0.0.0/8").includes("10.0.0.1")`
- **THEN** a `TypeError` is raised reading `#includes's address must be an address or a network, got a str`
