# 232. Quopri is an injected class mirroring the quopri module

Date: 2026-12-08

## Status

Accepted

## Context

A POOP program that writes or reads a quoted-printable mail body can reach `Binascii.b2a_qp` and `a2b_qp` (ADR 212), but not `quopri`, the module mail code reaches for, and `import quopri` is refused (ADR 9).

The project owner asked for `quopri` under the rules set for `Math` (ADR 94). `quopri.__all__` holds `encodestring` and `decodestring`, over bytes, and `encode` and `decode`, which read one binary file and write another.

## Decision

`Quopri` is injected into every program beside the other injected classes. It has no instances. It is built as `Base64` is (ADR 110), on its guards.

- `encodestring(s, quotetabs, header)` and `decodestring(s, header)` take a `bytes`, a `bytearray` or a `memoryview` and answer a `bytes`.
- `encode(input, output, quotetabs, header)` and `decode(input, output, header)` take `File`s opened as bytes, a file on disk or an `Io.BytesIO` (ADR 230), and answer `None`.

Nothing of `quopri.__all__` is left out.

A wrong kind is refused in POOP's words, naming the message and the argument, as ADR 38 asks: `Quopri.encodestring("a")` answers `#encodestring's s must be a bytes-like object, got a str`.

## Consequences

- `import quopri` is answered with `import is forbidden — quopri is already in scope as Quopri, as in Quopri.encodestring(b"a=b")`. The general sentence lists `Quopri` among the injected names.
- A program's own class named `Quopri` is refused as a shadow of an injected name.
- `tests/test_types/test_quopri.py` holds `Quopri` to `quopri.__all__`: a name a later Python adds fails it until `Quopri` answers it.
