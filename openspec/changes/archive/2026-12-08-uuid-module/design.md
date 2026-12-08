# Design

The decision, its alternatives and its consequences are ADR 108
(`doc/adr/0108-uuid-is-an-injected-class-mirroring-the-uuid-module.md`).
This file keeps what is specific to the change.

## 1. `Uuid` is built like `Re`

`poop/types/uuid_.py` holds a `@final` class `Uuid(Object, name="Uuid")` with
`__slots__ = ()`, a refusing `__new__`, its functions as `@staticmethod`s and
its constants as class attributes. `poop/transformers/uuid_.py` holds
`NAMESPACE = {"Uuid": Uuid}`, added to `_BINDING_SOURCES`.

## 2. `UUID` wraps the native

`UUID(_OrderedMixin, _ValueEqMixin, Object, name="UUID")` keeps a
`uuid.UUID` in `_value`, so equality, ordering and hashing are the native's.
Its `__init__` takes Python's keywords and unwraps each: `hex` a `str`,
`bytes` and `bytes_le` a bytes-like object, `fields` a `tuple` or `list` of
`int`s, `int` and `version` an `int`. `__str__` is the canonical text and
`__repr__` Python's `UUID('…')`. `__int__` answers the 128-bit value, and
`poop/transformers/int.py` converts a `UUID` as it converts a `Decimal`.

The messages named `int` and `bytes` shadow the builtins inside the class
body, so the class's own annotations reach them through `builtins`.

## 3. Arguments and errors

`uuid3` and `uuid5` take a `UUID` namespace and a `str` or `bytes` name.
`uuid8`'s `a`, `b` and `c` are optional `int`s. Calls that can fail map
`ValueError` and `TypeError` to their mirrors with `uuid`'s sentence.
