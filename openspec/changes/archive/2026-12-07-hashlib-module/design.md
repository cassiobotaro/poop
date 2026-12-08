# Design

The decision, its alternatives and its consequences are ADR 109
(`doc/adr/0109-hashlib-is-an-injected-class-mirroring-the-hashlib-module.md`).
This file keeps what is specific to the change.

## 1. `Hashlib` is built like `Re`

`poop/types/hashlib_.py` holds a `@final` class `Hashlib(Object,
name="Hashlib")` with `__slots__ = ()` and a refusing `__new__`.
`poop/transformers/hashlib_.py` holds `NAMESPACE = {"Hashlib": Hashlib}`,
added to `_BINDING_SOURCES`.

The twelve fixed constructors are built by one factory, each a static method
named after its algorithm with Python's `(data=b"", *, usedforsecurity=True)`.
`blake2b` and `blake2s` are attributes holding the POOP classes, as Python's
are classes.

## 2. The hash types

A private `_Hash(Object)` holds the native object and answers `name()`,
`digest_size()`, `block_size()`, `update` (answering `none`, ADR 29) and
`copy`. `_FixedHash` adds `digest()` and `hexdigest()`. `HASH` and `HASHXOF`
are `@final`, refuse construction and are built by a private `_of`; `HASHXOF`
answers `digest(length)` and `hexdigest(length)`. `_Blake2` takes BLAKE2's
parameters in `__init__`; `blake2b` and `blake2s` set the native class and
the four size constants. Every type prints as Python's repr.

Which POOP type wraps a native is read from the native's class, so
`Hashlib.new("shake_256")` answers a `HASHXOF` and `Hashlib.new("blake2b")` a
`blake2b`.

## 3. Arguments

Data goes through a guard that accepts `bytes`, `bytearray` and
`memoryview`. Algorithm names must be a `str`; flags a `bool`; counts go
through `an_int`. `new` hands its extra keywords to `blake2b` or `blake2s`,
and refuses them for any other algorithm.

`algorithms_guaranteed` and `algorithms_available` are `frozenset`s of `str`:
they are built once and shared by every program the process runs.

## 4. Errors

Every call into `hashlib` maps `ValueError`, `TypeError` and `OverflowError`
to their mirrors with `hashlib`'s sentence.
