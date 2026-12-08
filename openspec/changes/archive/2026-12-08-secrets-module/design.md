# Design

The decision, its alternatives and its consequences are ADR 112
(`doc/adr/0112-secrets-is-an-injected-class-mirroring-the-secrets-module.md`).
This file keeps what is specific to the change.

## 1. `Secrets` is built like `Random`

`poop/types/secrets_.py` holds a `@final` class
`Secrets(Object, name="Secrets")` with `__slots__ = ()`, a `__new__` that
refuses, `DEFAULT_ENTROPY` as an `Int` attribute and its functions as
`@staticmethod`s. `poop/transformers/secrets_.py` holds
`NAMESPACE = {"Secrets": Secrets}`, added to `_BINDING_SOURCES`, which also
reserves the name against shadowing.

## 2. Natives

Each message guards its arguments and calls the function of Python's
`secrets` itself, so the randomness is the operating system's, as Python's is.
`choice` reads its population through `Random`'s guard (`_population` in
`random_.py`), so it takes the same sequences `Random.choice` takes and the
element drawn is the one the `list` holds.

## 3. Refusals

CPython's sentences for a bad value name no message (`Upper bound must be
positive.`, `number of bits must be non-negative`, `size cannot be negative`),
so each is checked before the call and worded as `Random`'s are:
`#randbelow's exclusive_upper_bound must be positive, got 0`,
`#token_hex's nbytes must be non-negative, got -1`. An empty `choice` keeps
`random`'s sentence, `Cannot choose from an empty sequence`, as
`Random.choice` does.

`compare_digest` takes two `str`s or two bytes-like values. A mix, or any
other kind, is refused as `#compare_digest expects two strs or two bytes,
got a str and a bytes`; a `str` with a non-ASCII character as
`#compare_digest compares ASCII strs only`, where CPython answers `comparing
strings with non-ASCII characters is not supported`.

## 4. `import secrets`

`no_import`'s table of mirrored modules gains `secrets` and its sentence.
