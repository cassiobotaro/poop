# 214. Text is coded in every encoding Python has

Date: 2026-12-12

## Status

Accepted

Supersedes [46. Text codecs are limited to four encodings, constructors included](0046-text-codecs-are-limited-to-four-encodings-constructors-included.md)

Amends [167. Codecs is an injected class mirroring part of the codecs module](0167-codecs-is-an-injected-class-mirroring-part-of-the-codecs-module.md)

Amends [34. Only the exceptions POOP can reach are mirrored](0034-only-the-exceptions-poop-can-reach-are-mirrored.md)

Amended by [215. A program registers its own codec](0215-a-program-registers-its-own-codec.md)

Amended by [216. A program adds and reads error handlers](0216-a-program-adds-and-reads-error-handlers.md)

Amended by [302. Text a file cannot code is a UnicodeError](0302-text-a-file-cannot-code-is-a-unicodeerror.md)

## Context

ADR 46 held every encoding and decoding to four encodings, `utf-8`, `utf-16`, `latin-1` and `ascii`, and three error handlers, `strict`, `ignore` and `replace`. A program could not read a file in `cp1252`, write `utf-32`, or keep a character with `backslashreplace`, though Python does all three. `Codecs` (ADR 167) followed the same table, so `Codecs.encode(text, "rot13")` was refused too.

POOP is Python with stronger object orientation. Its one legitimate limit is introspection and the interpreter's internals. A codec is neither: it turns text into bytes and back, and the registry Python ships is the same in every program. Limiting it was a premise POOP added, not one Python has.

ADR 46 also kept the `Unicode*` exceptions out, rewording an encoding failure as a `ValueError`, since their constructors take five arguments and their sentence names the codec. With every encoding taken, a failure is Python's own, and the reworded sentence hid where it happened.

## Decision

`str.encode`, `bytes.decode`, `bytearray.decode`, the `bytes` and `bytearray` converters and every message that takes an `encoding` or `errors` argument take every encoding and every error handler Python's registry holds. `poop/types/_codec.py` checks the kind of both arguments only, and hands them to CPython.

A failure is Python's: an unknown encoding is `LookupError: unknown encoding: nope`, an unknown handler `LookupError: unknown error handler name 'nope'`, and text an encoding cannot carry is `UnicodeEncodeError: 'ascii' codec can't encode character '\xe9' in position 0: ordinal not in range(128)`. The one sentence reworded is CPython's refusal of a codec that is not a text encoding, since it advises a call: `"ab".encode("rot13")` is `LookupError: 'rot13' is not a text encoding — the Codecs message encode takes any codec`.

`UnicodeError`, `UnicodeEncodeError`, `UnicodeDecodeError` and `UnicodeTranslateError` are mirrored, in Python's tree under `ValueError`. A handler that catches one reads `encoding`, `object`, `start`, `end` and `reason` from it.

`Codecs.encode`, `Codecs.decode`, `Codecs.lookup`, the incremental codecs and `iterencode` and `iterdecode` take any codec, `rot13` and `base64` included, with text or bytes as the codec takes. A codec handed the wrong one is refused in POOP's words: `Codecs.encode(b"x", "utf-8")` is `TypeError: #encode: this codec does not take a Bytes`.

## Consequences

A POOP program reads and writes text in the encodings a Python program does, and catches the same exceptions when one fails.

Code that caught a `ValueError` still catches an encoding failure, since `UnicodeError` sits under it.

`register`, `register_error`, `lookup_error` and the `*_errors` handlers are still left out of `Codecs` by this decision; a later decision takes them.
