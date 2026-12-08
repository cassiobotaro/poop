# Design

The decision, its alternatives and its consequences are ADR 110
(`doc/adr/0110-base64-is-an-injected-class-mirroring-the-base64-module.md`).
This file keeps what is specific to the change.

## 1. `Base64` is built like `Re`

`poop/types/base64_.py` holds a `@final` class `Base64(Object, name="Base64")`
with `__slots__ = ()`, a `__new__` that refuses, its functions as
`@staticmethod`s and `MAXLINESIZE` and `MAXBINSIZE` as `Int` class attributes.
`poop/transformers/base64_.py` holds `NAMESPACE = {"Base64": Base64}`, added
to `_BINDING_SOURCES`, which also reserves the name.

## 2. Arguments

Each function keeps Python's parameter names, positions and keyword-only
markers. Data to encode goes through a guard that accepts `bytes`,
`bytearray` and `memoryview`; data to decode, `altchars` of a decoder,
`map01` and `ignorechars` also accept a `str`, which `base64` itself requires
to be ASCII. Flags (`padded`, `validate`, `casefold`, `pad`, `adobe`,
`foldspaces`, `canonical`) must be a `bool`; `wrapcol` goes through `an_int`.

`b64decode`'s `validate` defaults to whether `ignorechars` was given. Both
default to `MISSING`, and an absent keyword is not passed, so `base64` decides.

## 3. Errors

Every call is wrapped: `binascii.Error` becomes a mirror built with
`exceptions.module_mirror(binascii.Error, "ValueError")`, and `ValueError`,
`TypeError` and `OverflowError` their mirrors, each with `base64`'s sentence.
The mirror is reached by no name, as `base64` exports none.
