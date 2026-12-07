# Proposal

## Why

A POOP program cannot take a square root. ADR 67 made the `math` functions
with one receiving type into messages of that type (`(9).isqrt()`,
`(2.5).isnan()`), and left the rest unreachable: `sqrt`, `log`, the
trigonometric functions, `hypot`, `fsum` and the constants `pi`, `e`, `tau`,
`inf` and `nan`. Each of them takes any real number, so none belongs to one
type, and `import math` is refused (ADR 9).

The project owner chose the shape: an injected `Math` class that mirrors
Python's `math` module, with its constants as attributes (`Math.pi`) and its
functions as class-side messages (`Math.sqrt(2)`). A number keeps only what
Python's `int` and `float` answer themselves, so the twelve messages ADR 67
put on `Int` and `Float` move to `Math`.

## What Changes

- **`Math` is injected into every program**, beside `Try`, `With`, `Async`
  and `AsyncWith`, and has no instances: `Math()` answers `Math has no
  instances — send its functions to the class, as in Math.sqrt(2)`.
- **The constants are attributes**, as in Python: `Math.pi`, `Math.e`,
  `Math.tau`, `Math.inf` and `Math.nan` are `float`s. They cannot be
  reassigned.
- **Every function of Python 3.15's `math` is a message of `Math`**, under its
  own name and with its own parameters: the 64 public functions, from `acos`
  to `ulp`, including `ceil`, `floor`, `trunc`, `pow`, `fmax`, `fmin` and the
  `math.integer` six. Each answers what `math` answers, as a POOP value.
- **BREAKING: `Int` no longer answers `isqrt`, `factorial`, `gcd`, `lcm`,
  `comb` and `perm`, and `Float` no longer answers `isnan`, `isinf`,
  `isfinite`, `isnormal`, `issubnormal` and `signbit`.** Python's `int` and
  `float` have none of them as methods. A program that sends one is told where
  it went: `int does not understand #factorial — it is Math's now: write
  Math.factorial(n)`. `Boolean` loses the six it delegated to `Int`.
- **Unchanged on the numbers:** `ceil`, `floor`, `trunc` and `round`, which
  Python's `int` and `float` answer through `__ceil__`, `__floor__`,
  `__trunc__` and `__round__`; `Math.floor(x)` answers the same value.
- **Refusals**: a wrong kind of argument in POOP's words (`#sqrt expects a
  real number, got a str`); a wrong value in CPython's sentence, raised as the
  mirror (`expected a nonnegative input, got -1.0`), per ADR 38, except where
  that sentence spells a function call, which keeps ADR 67's wording
  (`#isqrt needs a non-negative argument, got -1`).
- **`import math` is told where math is**: `import is forbidden — math is
  already in scope as Math, as in Math.sqrt(2)`. Every other import's sentence
  lists `Math` among the injected names.
- **New ADR 94**, superseding ADR 67.
- **Docs**: `README.md` (a short *Math* section), `MIGRATION.md` (the import
  row, a `Math` section, and the twelve messages removed), `AGENTS.md` (five
  user-facing names, `Math` as the one mirrored module).

## Capabilities

### New Capabilities
- `math-type`: the injected `Math` class, its constants and functions, what
  each answers and what each refuses.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Math`, and `import math` names
  `Math`.
- `float-type`: the three requirements for the float predicates are removed.
  (`int-type` and `boolean-type` hold no requirement for the integer six, so
  they need no delta.)
- `does-not-understand`: a moved message names its `Math` spelling.

## Impact

- Code: `poop/types/math_.py` (new), `poop/transformers/math_.py` (its
  namespace), `poop/transformers/_registry.py`, `poop/validators/no_import.py`,
  `poop/types/int.py`, `poop/types/float.py`, `poop/types/boolean.py`,
  `poop/types/_selectors.py`.
- Tests: `tests/test_types/test_math.py` (new), the int, float and boolean
  tests of the moved messages, `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Examples: any that send a moved message.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0094-*.md`, ADR
  67's status.

## Out of scope

- **`Math.integer`.** Python 3.15's `math.integer` namespace holds the same six
  functions `math` still answers; one spelling is enough.
- **`cmath`.** `Complex` answers no `math` function today; whether a `CMath`
  should exist is its own decision.
- **Any other stdlib module.** `Math` is the one exception ADR 94 argues for;
  `import` stays refused.
