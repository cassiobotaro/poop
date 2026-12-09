# 289. A refusal spells none, a file opened as text or bytes, and a list of strs

Date: 2026-12-09

## Status

Accepted

Amends [49. `raise_` is a class-side message, `raise_from` an instance one](0049-raise-is-a-class-side-message-raise-from-an-instance-one.md)

Amends [123. Difflib is an injected class mirroring the difflib module](0123-difflib-is-an-injected-class-mirroring-the-difflib-module.md)

Amends [127. Tomllib is an injected class mirroring the tomllib module](0127-tomllib-is-an-injected-class-mirroring-the-tomllib-module.md)

Amends [129. Functools is an injected class mirroring the functools module](0129-functools-is-an-injected-class-mirroring-the-functools-module.md)

Amends [146. Array is the array type and carries the array module](0146-array-is-the-array-type-and-carries-the-array-module.md)

Amends [254. Ftplib is an injected class mirroring the ftplib module](0254-ftplib-is-an-injected-class-mirroring-the-ftplib-module.md)

## Context

ADR 38 words a wrong kind in POOP's words: `#selector's role must be a kind, got a kind`. The mirrors written in parallel batches spelled the same kinds in more than one way:

- `or none` in eighteen sentences and `or None` in eight, as `#timeout expects a number or None` beside `#timeout must be an int, a float or none`.
- `a file opened as bytes` and `a file opened as text` in twelve, beside `a File opened as text`, `a File opened as binary`, `a file opened in binary mode` and `a File opened in binary mode`.
- `a list of str` in ten and `a list of strs` in three.

A reader who meets two spellings of one kind has to wonder whether they name two things.

## Decision

A refusal spells a kind one way:

- The absent value is `none`, lower case, as a kind among kinds: `a str or none`, `an int, none or a block`.
- An open file is `a file opened as text` or `a file opened as bytes`, whichever mode `Path.open` gave it, never `File` or `binary mode`. A file of the wrong mode is described the same way after `got`.
- A list of a kind is `a list of strs`, the kind in the plural, as `must hold strs` already reads.

CPython's own sentences, which ADR 38 passes through for a wrong value, keep CPython's spelling.

## Consequences

- About thirty sentences change, in `Async`, `defaultdict`, `raise_from`, `Sqlite3`, `Functools`, `Locale`, `Reprlib`, `Getpass`, `Traceback`, `Ftplib`, `Array`, `Tomllib`, `ZoneInfo`, `Argparse`, `Calendar`, `Difflib`, `Http.cookies`, `Smtplib`, `Ssl` and `Urllib.request`, with the tests and specs that quote them.
- The sentences quoted in ADRs 49, 123, 127, 129, 146 and 254 are the ones those decisions were made with; this ADR amends their spelling.
- A new mirror follows these spellings.
