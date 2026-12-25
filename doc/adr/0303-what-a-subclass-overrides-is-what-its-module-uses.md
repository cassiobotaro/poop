# 303. What a subclass overrides is what its module uses

Date: 2026-12-24

## Status

Accepted

Amends [115. Csv is an injected class mirroring the csv module](0115-csv-is-an-injected-class-mirroring-the-csv-module.md)

Amends [157. Configparser is an injected class mirroring the configparser module](0157-configparser-is-an-injected-class-mirroring-the-configparser-module.md)

Amends [295. Random.Random and SystemRandom are generators a program holds](0295-random-random-and-systemrandom-are-generators-a-program-holds.md)

Amended by [317. What a mirror's object sends itself reaches the override](0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md)

## Context

Python's modules send some messages to the object they are part of: `Random.uniform` draws from `self.random()`, a parser folds every option through `self.optionxform`, and `csv` reads a dialect's class for its settings. POOP hands the work to a native object, which sent those to itself, so a program's override was accepted and never ran:

- `class Half(Random.Random)` with its own `random` answered it to `random()`, and `uniform`, `choice` and `shuffle` drew from Python's.
- `optionxform` written as a method of a parser's subclass was ignored, and so was `BOOLEAN_STATES`.
- `class Semi(Csv.excel): delimiter = ";"` read with a comma. ADR 115 gives as the reason that POOP has no class attributes to override, and it has had them since ADR 277.

## Decision

- A generator whose class overrides `seed`, `random`, `getrandbits`, `normalvariate` or `gammavariate` draws through the override wherever Python's sends that message, and picks an integer by whichever of `getrandbits` and `random` is the more derived, as Python's does.
- A parser folds options with the `optionxform` its class writes, from the `defaults` on, and reads the `BOOLEAN_STATES` in its body.
- A dialect takes the settings its class writes in its body. A keyword still wins over them.

## Consequences

- The Python spelling of a custom dialect, parser or generator runs unchanged.
- A subclass that overrides none of these pays nothing.
