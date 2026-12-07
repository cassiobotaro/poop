# Design

The decision, its alternatives and its consequences are ADR 95
(`doc/adr/0095-random-is-an-injected-class-mirroring-the-random-module.md`).
This file keeps what is specific to the change.

## 1. `Random` is built like `Math`

`poop/types/random_.py` holds a `@final` class `Random(Object, name="Random")`
with `__slots__ = ()` and a `__new__` that refuses. Its functions are
`@staticmethod`s. `poop/transformers/random_.py` holds
`NAMESPACE = {"Random": Random}`, added to `_BINDING_SOURCES` after
`_MATH_NAMESPACE`, which also reserves the name against shadowing.

## 2. One private generator

The module holds `_GENERATOR = random.Random()`, and every message calls the
method of that instance. The host's `random` module state is never touched, so
the REPL, the test suite and the interpreter's own code cannot perturb or be
perturbed by a program's `Random.seed`. The generator lives as long as the
process, as `random`'s module generator does: two programs run in one process
share it, which is also what two modules in one Python program do.

## 3. Arguments

Numbers go through `an_int` and `a_number(real=True)` from
`poop/types/_argument.py`. An absent optional argument is `none` or Python's
`None` (`_is_absent`). `seed` takes `none`, an `int`, a `float`, a `bool`, a
`str`, a `bytes` or a `bytearray`, the kinds Python 3.11+ accepts, unwrapped to
the native. `setstate` takes the `tuple` `getstate` answered; `getstate`'s
native tuple is wrapped with `to_poop` and unwrapped with `to_python`, which
round-trip it.

A population is read through a small `Sequence` view: a `list` or a `tuple`
hands over its `_items`, so the element drawn is the element held; a `str`,
`bytes`, `bytearray` or `range` is read through its native and each element
drawn is wrapped with `to_poop` on the way out. The view is lazy, so
`Random.choice(range(10 ** 12))` does not build a list. `weights` and
`cum_weights` are collections of real numbers, unwrapped in full.

`shuffle` takes a `list`, whose `_items` it shuffles, or a `bytearray`, whose
native buffer it shuffles. Anything else is refused before `random` runs.

## 4. Refusals

Every call into the generator is wrapped as `Math`'s are: `ValueError`,
`IndexError`, `OverflowError` and `ZeroDivisionError` are raised as their
mirrors with `random`'s sentence (ADR 38). Two sentences spell a call and are
checked before the call instead: `randrange`'s and `randint`'s empty range
(`empty range in randrange(5, 4)`, which `randint` reports under
`randrange`'s name) and `randrange`'s zero step (`zero step for randrange()`).
`setstate`'s version mismatch names `Random.setstate()`; a state that is not a
`tuple` is refused first, and a malformed one is answered with
`#setstate expects a state that #getstate answered`.
