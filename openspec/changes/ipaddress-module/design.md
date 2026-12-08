# Design

The decision, its alternatives and its consequences are ADR 261
(`doc/adr/0261-ipaddress-is-an-injected-class-mirroring-the-ipaddress-module.md`).
This file keeps what is specific to the change.

## 1. `Ipaddress` is built like `Uuid`

`poop/types/ipaddress_.py` holds a `@final` class `Ipaddress(Object,
name="Ipaddress")` with `__slots__ = ()`, a `__new__` that refuses, and the
module's classes, exceptions and constants as attributes.
`poop/transformers/ipaddress_.py` holds `NAMESPACE = {"Ipaddress":
Ipaddress}`, added to `_BINDING_SOURCES`, which also reserves the name
against shadowing.

## 2. Six wrappers over Python's objects

Each of the six classes wraps Python's object in `_value`. A private base
holds what all six answer (the attributes they share, equality, ordering,
hashing and text); `_Address` adds `packed`, `int` and the arithmetic,
`_Interface` the interface's attributes, and `_Network` the collection
protocol through `_IterableMixin`, `includes` and `at`. Each attribute is a
`property` that reads Python's attribute and turns its answer into a POOP
value: one of the six wrappers, a `tuple`, or what `to_poop` answers.

## 3. Arguments, answers and failures

An address argument is a `str`, an `int`, a `bytes`, a wrapper or a `tuple`
of them; anything else is refused naming the message. A failure of
`ipaddress`'s is raised as its mirror through `poop_class_of`, which knows
the two module mirrors `module_mirror` builds. The iterators guard each step,
since `subnets` and `address_exclude` refuse a wrong argument only when
walked.

## 4. `import ipaddress`

`no_import`'s table of mirrored modules gains `ipaddress`, with its sentence.
