# 149. Binascii is an injected class mirroring the binascii module

Date: 2026-12-08

## Status

Accepted

Amended by [252. A flag takes an int, as Python's do](0252-a-flag-takes-an-int-as-python-s-do.md)

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. ADR 110 mirrored `base64`, whose functions sit on `binascii`'s, and ADR 120 `zlib`, which also answers `crc32`. A POOP program that prints a digest as hexadecimal pairs separated by colons, decodes quoted-printable or uuencoded text, or needs a CRC-16 has none of that in either, and `import binascii` is refused (ADR 9).

The project owner asked for `binascii` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `bytes` has `hex` and `fromhex`, which POOP's has too; the encoders and decoders of `binascii` have no method behind them.

Python 3.15's `binascii` holds nineteen functions, ten alphabets and two exceptions, `Error`, a `ValueError`, and `Incomplete`, which nothing raises any longer.

## Decision

`Binascii` is injected into every program beside the other injected classes. It has no instances.

- Every public name of Python 3.15's `binascii` is mirrored under its own name. The alphabets are `bytes` attributes.
- The functions are messages of the class with `binascii`'s parameters, positional and keyword as Python has them. An encoder answers a `bytes`; a decoder answers a `bytes`; `crc32` and `crc_hqx` answer an `int`.
- Data is a `bytes`, a `bytearray` or a `memoryview`, and a decoder also takes an ASCII `str`, as in Python. A flag is a `bool`: CPython reads any value as a truth value, and POOP has no truthiness. The guards are `Base64`'s, so the two modules refuse in the same words.
- `Error` is the mirror `Base64` already raises for `binascii.Error`, so `except_(Binascii.Error, …)` catches a malformed `Base64.b64decode` too, as in Python. `Incomplete` is mirrored under `Exception`.

A wrong kind is refused in POOP's words, naming the message and the argument (`#hexlify's data must be a bytes-like object, got an int`), as ADR 38 asks; CPython's `a bytes-like object is required, not 'int'` names neither. `binascii`'s own sentences, `Non-hexadecimal digit found`, `Incorrect padding`, `sep must be length 1.`, name the fault in the data and pass through.

## Consequences

- `import binascii` is answered with `import is forbidden — binascii is already in scope as Binascii, as in Binascii.hexlify(b"hi")`. The general sentence lists `Binascii` among the injected names.
- A program's own class named `Binascii` is refused as a shadow of an injected name.
- `tests/test_types/test_binascii.py` holds `Binascii` to `dir(binascii)`: a name a later Python adds fails it until `Binascii` answers it.
