# 110. Base64 is an injected class mirroring the base64 module

Date: 2026-12-07

## Status

Accepted

Amended by [290. What was left out for want of files, warnings or the machine is mirrored](0290-what-was-left-out-for-want-of-files-warnings-or-the-machine-is-mirrored.md)

Amended by [335. A flag takes an int, as Python's do](0335-a-flag-takes-an-int-as-python-s-do.md)

## Context

A POOP program cannot encode bytes as Base64 or read them back. `import base64` is refused (ADR 9). Python's `bytes` has `hex()` and `fromhex()`, which POOP's `bytes` already answers, but no Base64 method. ADRs 94 to 100 mirror `math`, `random`, `statistics`, `decimal`, `re` and `json`, and leave every other module to its own decision.

The project owner asked for `base64`, built as the other modules are, under two rules. A module's constants are attributes, as in Python. A POOP type answers a message only if Python's own type has the equivalent builtin or method.

`base64` takes and answers bytes. Its decoders also take an ASCII `str`. `encode` and `decode` read from and write to file objects. A malformed encoding raises `binascii.Error`, a `ValueError` subclass that `base64` documents and does not export. In Python 3.15, `b64decode`'s `validate` defaults to whether `ignorechars` was given.

## Decision

`Base64` is injected into every program beside the other mirrored modules. It has no instances.

Every function of Python 3.15's `base64.__all__` except `encode` and `decode` is a message of `Base64`, under its name and with its parameters, positional and keyword-only as Python has them. `MAXLINESIZE` and `MAXBINSIZE` are `int` attributes.

Data to encode is a `bytes`, `bytearray` or `memoryview`. A decoder also takes a `str`. Every function answers a POOP `bytes`. An absent `validate` or `ignorechars` is not passed to `b64decode`, so `base64` reads it as Python does.

`binascii.Error` has a mirror built under `ValueError`'s and reached by no name, as no attribute of `base64` reaches it.

Nothing is added to `Bytes`.

Refusals follow ADR 38: a wrong kind of argument in POOP's words (`#b64encode's s must be a bytes-like object, got a str`, `#b64encode's padded must be a bool, got an int`), and a wrong value in `base64`'s sentence, raised as the mirror (`Error: Incorrect padding`, `ValueError: invalid altchars: b'abc'`).

## Consequences

- `import base64` is answered with `import is forbidden — base64 is already in scope as Base64, as in Base64.b64encode(b"hi")`.
- A program catches a malformed encoding with `except_(ValueError, …)`, as a Python program that does not import `binascii` does. It cannot name `binascii.Error`.
- A flag must be a `bool`: `padded=1` is refused, where Python reads any value's truth.
- A program cannot encode a file, as it cannot read one.
- A function a later Python adds to `base64` fails `tests/test_types/test_base64.py` until `Base64` answers it or the test lists it as left out.
