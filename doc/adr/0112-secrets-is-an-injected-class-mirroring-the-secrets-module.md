# 112. Secrets is an injected class mirroring the secrets module

Date: 2026-12-07

## Status

Accepted

## Context

ADRs 94 to 104 made `Math`, `Random`, `Statistics`, `Decimal`, `Fraction`, `Re`, `Json`, `String`, `Textwrap` and the enum names injected mirrors of Python's modules; every other module is its own decision. A POOP program that needs a password-reset token, a session key or a hard-to-guess link has only `Random`, whose generator is seedable and, as Python's documentation says of `random`, not for secrets. `import secrets` is refused (ADR 9).

The project owner asked for `secrets` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. No builtin type has a `token_hex`, a `randbelow` or a `compare_digest`, so the functions cannot be messages of a value.

`secrets.__all__` holds seven functions and `SystemRandom`, which is `random.SystemRandom` re-exported. The module also holds `DEFAULT_ENTROPY`, the byte count a token takes when none is given.

## Decision

`Secrets` is injected into every program beside the other mirrored names. It has no instances.

- `choice`, `randbelow`, `randbits`, `token_bytes`, `token_hex`, `token_urlsafe` and `compare_digest` are messages of the class, with `secrets`'s parameters: `Secrets.token_hex(16)`. Each calls Python's `secrets`, so the randomness is the operating system's and never `Random`'s seedable generator.
- Each answers a POOP value: `token_bytes` a `bytes`, `token_hex` and `token_urlsafe` a `str`, `randbelow` and `randbits` an `int`, `compare_digest` a `bool`, and `choice` the element drawn, taken from the same sequences `Random.choice` takes.
- `Secrets.DEFAULT_ENTROPY` is an `int` attribute, as `Math.pi` is.
- `SystemRandom` is left out. It is `random`'s class, and ADR 95 left `random`'s generator classes out of `Random`; a generator a program can hold is a decision for `Random`, not for `Secrets`.

Refusals follow ADR 38 and ADR 94: a wrong kind in POOP's words (`#token_hex's nbytes must be an int, got a str`, `#compare_digest expects two strs or two bytes, got a str and a bytes`). CPython's sentences for a wrong value name no message (`Upper bound must be positive.`, `size cannot be negative`), so POOP words them as `Random` does: `#randbelow's exclusive_upper_bound must be positive, got 0`, `#token_hex's nbytes must be non-negative, got -1`. An empty `choice` keeps `random`'s sentence, as `Random.choice` does.

## Consequences

- `import secrets` is answered with `import is forbidden — secrets is already in scope as Secrets, as in Secrets.token_hex(16)`. The general sentence lists `Secrets` among the injected names.
- A program's own class named `Secrets` is refused as a shadow of an injected name.
- A function a later Python adds to `secrets.__all__` fails `tests/test_types/test_secrets.py` until POOP answers it.
- A Python program that draws its secrets through `secrets.SystemRandom()` rewrites the draw with `Secrets.choice`, `Secrets.randbelow` or `Secrets.randbits`.
