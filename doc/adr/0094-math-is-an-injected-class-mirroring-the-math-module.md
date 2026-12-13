# 94. Math is an injected class mirroring the math module

Date: 2026-12-07

## Status

Accepted

Supersedes [67. Single-receiver `math` functions are messages of their type](0067-single-receiver-math-functions-are-messages-of-their-type.md)

Amended by [330. Math and Statistics take decimals and fractions](0330-math-and-statistics-take-decimals-and-fractions.md)

Amended by [115. A Python attribute is an attribute](0115-a-python-attribute-is-an-attribute.md)

## Context

ADR 67 made a `math` function a message of its type when one type was its only receiver: `Int` answered the `math.integer` six and `Float` the six float predicates. Every other `math` function takes any real number, so none of them had a type to live on, and `import math` is refused (ADR 9). A POOP program could not take a square root, a logarithm or a sine, and could not name `pi`.

Three shapes were weighed: the functions as messages of the numbers (`(2).sqrt()`, Smalltalk's `2 sqrt`), an injected `Math` class (`Math.sqrt(2)`), and allowing `import math`. Messages on the numbers extend ADR 67 and add no name, but put on `int` and `float` dozens of messages Python's own `int` and `float` do not answer, and need a class-side spelling for the constants. Allowing `import math` reopens ADR 9 for one module and hands a program raw CPython functions that answer raw floats.

The project owner chose the injected class, with the constants as attributes as Python spells them, and set the rule for what stays on a number: a message a number answers has a Python builtin or a method of Python's `int` or `float` behind it. ADR 67's twelve have neither: `int` has no `factorial` method and `float` no `isnan`.

## Decision

`Math` is injected into every program beside `Try`, `With`, `Async` and `AsyncWith`. It has no instances.

Its constants are attributes, `Math.pi`, `Math.e`, `Math.tau`, `Math.inf` and `Math.nan`, each a `float`. A POOP accessor is otherwise a message, `(1.5).real()`; the constants follow Python because the class mirrors a Python module, and a module's constants are attributes there.

Every public function of Python 3.15's `math` is a message of `Math`, under its name and with its parameters, answering `math`'s value as a POOP value. `math.integer` is not mirrored as a namespace: its six functions are `math`'s under the same names.

A number keeps only what has a Python builtin or a method of `int` or `float` behind it. `Int`'s `isqrt`, `factorial`, `gcd`, `lcm`, `comb` and `perm`, and `Float`'s `isnan`, `isinf`, `isfinite`, `isnormal`, `issubnormal` and `signbit` move to `Math`; `Boolean` loses the six it delegated. `ceil`, `floor`, `trunc` and `round` stay, as `int` and `float` answer `__ceil__`, `__floor__`, `__trunc__` and `__round__`; `Math.floor(x)` answers the same value as `x.floor()`.

Refusals follow ADR 38: a wrong kind in POOP's words (`#sqrt expects a real number, got a str`), a wrong value in `math`'s sentence raised as the mirror (`expected a nonnegative input, got -1.0`). The four integer functions whose CPython sentence spells a call keep ADR 67's wording, an argument now where it said a receiver: `#isqrt needs a non-negative argument, got -1`.

## Consequences

- **Breaking:** a program that sends one of the twelve to a number is refused. The refusal names the `Math` spelling: `int does not understand #factorial — it is a Math function: Math.factorial(5)`.
- `import math` is answered with `import is forbidden — math is already in scope as Math, as in Math.sqrt(2)`.
- POOP mirrors one stdlib module. ADR 9's ban on `import` stands, and another module is its own decision.
- A function a later Python adds to `math` fails `tests/test_types/test_math.py` until `Math` answers it.
- `Complex` answers no `math` function, and `cmath` is not mirrored.
