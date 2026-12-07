# Proposal

## Why

A POOP program cannot roll a die. `import random` is refused (ADR 9), and no
POOP type answers a random value. ADR 94 made `math` the one mirrored module
and left any other module to its own decision. The project owner asked for
`random` next, built as `Math` is: an injected class named after the module,
whose functions are class-side messages under Python's names and parameters.

## What Changes

- **`Random` is injected into every program**, beside `Try`, `With`,
  `Async`, `AsyncWith` and `Math`, and has no instances: `Random()` answers
  `Random has no instances — send its functions to the class, as in
  Random.randint(1, 6)`.
- **Every function of Python 3.15's `random` module is a message of
  `Random`**, under its own name and with its own parameters: `seed`,
  `getstate`, `setstate`, `random`, `uniform`, `triangular`, `randint`,
  `randrange`, `getrandbits`, `randbytes`, `choice`, `choices`, `sample`,
  `shuffle` and the ten distributions (`gauss`, `normalvariate`,
  `binomialvariate`, …). Each answers what `random` answers, as a POOP value:
  `Random.random()` a `float`, `Random.randint(1, 6)` an `int`,
  `Random.sample(xs, 2)` a `list`, `Random.randbytes(4)` a `bytes`.
- **One generator, private to POOP.** The class draws from its own
  `random.Random` instance, so `Random.seed(42)` makes a program's draws
  repeatable without touching the host interpreter's global generator.
- **Sequences are POOP's.** `choice`, `choices` and `sample` take a `list`,
  `tuple`, `str`, `bytes`, `bytearray` or `range`; an element drawn from a
  `list` or `tuple` is the element itself, not a copy. A `set` or a `dict` is
  refused as Python 3.11+ refuses it, in POOP's words.
- **`shuffle` mutates**, as in Python: `Random.shuffle(xs)` reorders a `list`
  or a `bytearray` in place and answers `none`, like `xs.sort()`.
- **No message on the numbers or collections.** Python's `int`, `float` and
  `list` have no random method, so by ADR 94's rule nothing is added to them.
- **Refusals**: a wrong kind of argument in POOP's words (`#randint's a must
  be an int, got a float`); a wrong value in `random`'s own sentence, raised as
  the mirror (`Cannot choose from an empty sequence`), except where that
  sentence spells a call (`empty range in randrange(5, 4)`), which POOP
  rewords (`#randint's range is empty: 5 to 4`).
- **`import random` is told where random is**: `import is forbidden — random
  is already in scope as Random, as in Random.randint(1, 6)`. Every other
  import's sentence lists `Random` among the injected names.
- **New ADR 95.**
- **Docs**: `README.md` (a short *Random* section), `MIGRATION.md` (the
  import row and a `Random` section), `AGENTS.md` (six user-facing names,
  `Random` as a mirrored module), and a new example.

## Capabilities

### New Capabilities
- `random-type`: the injected `Random` class, its functions, what each answers
  and what each refuses.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Random`, and `import random`
  names `Random`.

## Impact

- Code: `poop/types/random_.py` (new), `poop/transformers/random_.py` (its
  namespace), `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_random.py` (new),
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Examples: `examples/idiomatic/dice.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0095-*.md`.
- Depends on the `math-messages` change, whose `Math` injection this one
  copies.

## Out of scope

- **Instances: `random.Random(seed)` and `random.SystemRandom()`.** An
  independent generator is a value a program holds, which `Random` as a
  no-instance class cannot be. If wanted, it is its own decision.
- **`random`'s undocumented constants** (`BPF`, `LOG4`, `NV_MAGICCONST`,
  `RECIP_BPF`, `SG_MAGICCONST`, `TWOPI`) and its command-line `main`.
- **`secrets`, `statistics` and any other module.**
