# 95. Random is an injected class mirroring the random module

Date: 2026-12-07

## Status

Accepted

Amended by [295. Random.Random and SystemRandom are generators a program holds](0295-random-random-and-systemrandom-are-generators-a-program-holds.md)

## Context

A POOP program cannot draw a random number. `import random` is refused (ADR 9), and no POOP type answers a random value. ADR 94 made `math` the one mirrored module and left any other module to its own decision.

The project owner asked for `random`, built as `Math` is: a class named after the module, injected with no import, whose functions are class-side messages under Python's names and parameters. The rule ADR 94 set for the numbers applies here too: a message a number or a collection answers has a Python builtin or a method of the Python type behind it. Python's `int`, `float` and `list` have no random method, so `(6).random()` or `xs.shuffle()` would add messages Python does not have.

Python's `random` functions are methods of one hidden module-level `random.Random` instance. The interpreter and its test suite run in the same process as every program, and the REPL runs many programs in one process.

`random.Random` and `random.SystemRandom` are classes a Python program instantiates to hold an independent generator. `Math` has no instances.

## Decision

`Random` is injected into every program beside `Try`, `With`, `Async`, `AsyncWith` and `Math`. It has no instances.

Every documented function of Python 3.15's `random` is a message of `Random`, under its name and with its parameters, answering `random`'s value as a POOP value: `Random.random()` a `float`, `Random.randint(1, 6)` an `int`, `Random.sample(xs, 2)` a `list`, `Random.randbytes(4)` a `bytes`, `Random.getstate()` a `tuple` that `Random.setstate` takes back. The undocumented constants (`BPF`, `TWOPI`, …), the command-line `main` and the two classes are not mirrored.

The messages draw from one `random.Random` instance private to POOP, never from the host's module generator. `Random.seed(42)` makes a program's draws repeatable and leaves Python's own `random` state as it was.

`choice`, `choices` and `sample` draw from a `list`, `tuple`, `str`, `bytes`, `bytearray` or `range`. An element drawn from a `list` or a `tuple` is the element it holds, not a copy. A `set` or a `dict` is refused, as Python 3.11+ refuses them. `shuffle` reorders a `list` or a `bytearray` in place and answers `none`, as `sort` and `reverse` do.

Refusals follow ADR 38 as `Math`'s do: a wrong kind in POOP's words (`#randint's a must be an int, got a float`), a wrong value in `random`'s sentence raised as the mirror (`Cannot choose from an empty sequence`). Where `random`'s sentence spells a call or names nothing (`empty range in randrange(5, 4)`, `zero step for randrange()`, `Cannot convert negative int`), POOP words it (`#randint's range is empty: 5 to 4`).

## Consequences

- `import random` is answered with `import is forbidden — random is already in scope as Random, as in Random.randint(1, 6)`.
- POOP mirrors two stdlib modules. ADR 9's ban on `import` stands, and each further module is its own decision.
- A program cannot hold an independent generator. Two programs run in one process share `Random`'s state, as two modules of one Python program share `random`'s.
- `Random` is not for secrets, as `random` is not, and `secrets` is not mirrored.
- A function a later Python adds to `random` fails `tests/test_types/test_random.py` until `Random` answers it.
