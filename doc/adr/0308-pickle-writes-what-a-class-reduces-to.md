# 308. Pickle writes what a class reduces to

Date: 2026-12-24

## Status

Accepted

Amends [168. Pickle is an injected class mirroring part of the pickle module](0168-pickle-is-an-injected-class-mirroring-part-of-the-pickle-module.md)

Amends [295. Random.Random and SystemRandom are generators a program holds](0295-random-random-and-systemrandom-are-generators-a-program-holds.md)

Amended by [335. A copy holds a storage of its own](0335-a-copy-holds-a-storage-of-its-own.md)

## Context

`Pickle.dumps` wrote an instance as its class and its attributes. A class that defines `__reduce__`, `__reduce_ex__` or `__getstate__` says something else is to be written, and Python writes that. POOP passed over the three without a word: a cache left out of the state was written, and an object made again with other arguments came back as it was.

A `Random.Random` was refused, and `Copy.copy` of one answered a generator that shared the first one's state, so a draw from either moved both. Python writes a generator with its state and copies it whole.

## Decision

- `dumps` asks a program's class for `__reduce_ex__`, handed the protocol, or `__reduce__`, and writes the class it names, the arguments, the state, the items to append and the entries to set. The class called must be one of the program's, since only those are found again by name; anything else is refused with `cannot pickle a Wrong — it must reduce to a tuple of one of the program's classes and the arguments it is called with`.
- A class that defines `__getstate__` is written with what it answers.
- A class built over a builtin, refused for the payload its attributes do not hold, is written when it says how to make it again.
- A generator is written as Python writes one, and read back; an instance of a program's subclass is written as its class and its state. A copy has a state of its own.

## Consequences

- A pickle of a `Random.Random` is Python's, byte for byte.
- `loads` calls `append` and `at_put` on what the data fills, where Python calls `append` and `[]=`.
