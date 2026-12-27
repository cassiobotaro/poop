# 123. Operator is an injected class mirroring the operator module

Date: 2026-12-08

## Status

Accepted

Amended by [263. An f-string is a template sent `format`, and unary minus and plus are messages](0263-an-f-string-is-a-template-sent-format-and-unary-minus-and-plus-are-messages.md)

Amended by [345. What Python prints of a callable or a counter is printed in POOP](0345-what-python-prints-of-a-callable-or-a-counter-is-printed-in-poop.md)

## Context

A POOP program cannot reach `operator`. `import operator` is refused (ADR 9). ADRs 94 to 107 mirror other modules and leave every other module to its own decision.

The project owner asked for `operator` under the rules set for those modules. A module's constants are attributes, as in Python. A POOP type answers a message only if Python's own type has the equivalent builtin or method. Python's `int` has no `add` method that takes two operands, so the functions of `operator` live on the module class alone.

`operator` hands an operator to code that takes a function: `functools.reduce(operator.add, xs)`, `sorted(rows, key=operator.itemgetter(1))`. POOP takes a block in the same places, so the functions are useful as they are.

POOP does not keep every operator. It keeps the binary ones (ADR 27) and replaced the rest with messages: `-a` with `a.negated()`, `~a` with `a.bit_invert()`, `not a` with `a.not_()`, `a is b` with `a.is_identical(b)`, `b in a` with `a.includes(b)`, `a[k]` with `a.at(k)`, `a[k] = v` with `a.at_put(k, v)`, `abs(a)` with `a.abs()`. `del a[k]` and `+a` have no POOP spelling: `no_del` says an object has no explicit destruction and `no_unary_plus` says to write the value. POOP's collections define none of `__getitem__`, `__contains__` or `__neg__`, so CPython's `operator.getitem([1], 0)` answers `'list' object is not subscriptable` about a POOP list.

`operator` also exports a dunder alias for most functions (`operator.__add__`), outside `__all__`.

Every class answers `is_none()` and `not_()` about itself, class-side (ADR 37), and a class-side message is found before the class's own entry of that name. `operator.is_none` and `operator.not_` take an operand.

## Decision

`Operator` is injected into every program beside the other mirrored modules. It has no instances.

Every name in Python 3.15's `operator.__all__` is reachable on it under that name and with its parameters:

- `attrgetter`, `itemgetter` and `methodcaller`, classes in CPython, are attributes holding POOP classes cloaked under those names. An instance is callable with one argument and goes wherever POOP takes a block, `key=` included. `itemgetter` sends `at`. `attrgetter` sends `get_attr` once per dotted part. `methodcaller` sends `get_attr` and calls what it answers. A private name is refused by `get_attr`, as everywhere. An instance prints as `<itemgetter>`, as a block prints `<block>`.
- The binary and in-place operators POOP keeps run through `operator` itself, so `Operator.add(a, b)` answers what `a + b` answers, and `Operator.iadd(xs, ys)` extends the program's own list.
- A function whose operator POOP replaced sends the message that replaced it: `neg` sends `negated`, `invert` and `inv` send `bit_invert`, `abs` sends `abs`, `not_` sends `not_`, `is_` and `is_not` send `is_identical` and `not_identical`, `is_none` and `is_not_none` send `is_none` and `not_none`, `contains` sends `includes`, `getitem` sends `at`, `setitem` sends `at_put`. A receiver that does not understand the message is refused as any send is: `Operator.neg([1])` answers `list does not understand #negated`.
- `delitem` sends `pop`, the message that removes an entry from a `list` or a `dict`, and answers `None`. `pos` answers `+a` for a number, so a `Decimal` is rounded to its context as in Python, and refuses anything else.
- `concat` and `iconcat` take a `str`, `bytes`, `bytearray`, `list` or `tuple` first, the POOP sequences, as CPython asks for a sequence.
- `truth`, `index`, `countOf`, `indexOf`, `length_hint` and `call` answer what Python's do, as POOP values. `index` takes an `int` or a `bool` and answers an `int` (ADR 47).
- `is_none` and `not_` are class-side messages of `Operator`'s own metaclass, which takes the operand. `Operator.is_none(x)` asks about `x`, as `operator.is_none(x)` does.

The dunder aliases are not mirrored, as no dunder is reachable (ADRs 15 and 33).

Refusals follow ADR 38. A wrong kind is refused in POOP's words: `#concat expects a sequence, got an int`, `#attrgetter expects a str, got an int`, `#index expects an int, got a float`. A getter called with the wrong number of arguments keeps CPython's sentence, `itemgetter expected 1 argument, got 2`. `indexOf`'s miss is reworded, since CPython's names a call (`sequence.index(x): x not in sequence`): `indexOf: the value is not in the collection`.

## Consequences

- `import operator` is answered with `import is forbidden — operator is already in scope as Operator, as in Operator.add(1, 2)`. The general sentence lists `Operator` among the injected names.
- A program's own class named `Operator` is refused as a shadow of an injected name.
- A name a later Python adds to `operator.__all__` fails `tests/test_types/test_operator.py` until `Operator` answers it.
- `Operator.is_none()` and `Operator.not_()` no longer answer about the class itself, as every other class's do. A program that asks needs the operand form.
- POOP has two spellings for every replaced operator: the receiver's message and `Operator`'s function. The function is the one to hand to a message that takes a block: `xs.reduce(0, Operator.add)`.
