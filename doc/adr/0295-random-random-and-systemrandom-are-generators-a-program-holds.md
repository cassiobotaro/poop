# 295. Random.Random and SystemRandom are generators a program holds

Date: 2026-12-17

## Status

Accepted

Amends [95. Random is an injected class mirroring the random module](0095-random-is-an-injected-class-mirroring-the-random-module.md)

Amended by [303. What a subclass overrides is what its module uses](0303-what-a-subclass-overrides-is-what-its-module-uses.md)

Amended by [308. Pickle writes what a class reduces to](0308-pickle-writes-what-a-class-reduces-to.md)

## Context

ADR 95 left `random.Random` and `random.SystemRandom` out, since `Random` has no instances and so cannot stand for one, and it accepted that a program cannot hold an independent generator. ADR 286 closed the list of mirrored modules and holds each mirror to answer as Python's module does. A Python program that keeps its own seeded generator, for a simulation or a test that must not disturb other draws, writes `random.Random(7)`; in POOP, `Random.Random(7)` answered `Random does not understand #Random`.

## Decision

- `Random.Random(x=None)` answers a generator with its own state, seeded as `Random.seed` seeds. It answers every function of `random` as a message, with `random`'s parameters and POOP's refusals, and draws what Python's `random.Random` draws from the same seed.
- `Random.SystemRandom(x=None)` answers a generator over the operating system's source, under `Random.Random`. `seed` does nothing, and `getstate` and `setstate` raise `NotImplementedError: System entropy source does not have state.`, as Python's do.
- `Random`'s class-side messages are the same functions sent to the one generator private to POOP, so the two forms cannot drift apart.
- A program subclasses either, as `class Dice(Random.Random)`, as it subclasses Python's.

## Consequences

- A program holds as many generators as it needs, and seeding one leaves `Random` and the others alone.
- `secrets.SystemRandom()` is written `Random.SystemRandom()`.
