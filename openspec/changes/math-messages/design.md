# Design

The decision, its alternatives and its consequences are ADR 94
(`doc/adr/0094-math-is-an-injected-class-mirroring-the-math-module.md`), which
supersedes ADR 67. This file keeps what is specific to the change.

## 1. `Math` is built like `Async`

`poop/types/math_.py` holds a `@final` class `Math(Object, name="Math")` with
`__slots__ = ()` and a `__new__` that refuses. Its functions are
`@staticmethod`s, the shape `Async` uses, so `Math.sqrt` resolves through
`PoopMeta.__getattribute__` as `Async.run` does. `poop/transformers/math_.py`
holds `NAMESPACE = {"Math": Math}`, added to `_BINDING_SOURCES` in
`poop/transformers/_registry.py`, which also reserves the name against
shadowing.

The constants are class attributes holding `Float`s. `cloak` puts the class in
`builtins`, so `PoopMeta.__setattr__` already refuses `Math.pi = 3` with
`_reject_builtin`'s sentence; nothing new is needed.

## 2. One table, not 64 hand-written methods

Each function is declared by its parameter kinds — `real`, `number` (a complex
allowed), `int`, `reals` (variadic), `collection` — and built by one factory
that guards each argument with `a_number`, `an_int` or `a_collection` from
`poop/types/_argument.py`, calls the `math` function on the natives, and
answers through `to_poop`. The keyword parameters (`isclose`'s `rel_tol` and
`abs_tol`, `nextafter`'s `steps`, `prod`'s `start`, `log`'s optional base) are
spelled out where they occur. A test compares the table's names with
`dir(math)` minus `integer`, so a Python release that adds a function fails the
suite rather than going unmirrored.

## 3. Value refusals

The factory catches `ValueError`, `OverflowError` and `ZeroDivisionError` from
`math` and raises the mirror with the same sentence, as ADR 43 requires. The
four integer functions whose CPython sentence spells a call (`isqrt() argument
must be nonnegative`, `factorial() not defined for negative values`, and
`comb`'s and `perm`'s `n must be a non-negative integer`) are checked before the
call and keep ADR 67's wording, with "argument" for "receiver":
`#isqrt needs a non-negative argument, got -1` and `#comb's k must be
non-negative, got -1`.

## 4. The moved messages

`Int`'s six, `Float`'s six and `Boolean`'s six delegations are deleted. The
hint lives in `poop/types/_selectors.py` beside `_cross_language_hint`: a set of
the twelve selectors keyed by the receiver's builtin name through its MRO, so a
program's `class Count(int)` gets it too. The hint writes the receiver's own
repr as the first argument, and `…` after it for the four functions that take
more.

## 5. `import math`

`NoImportValidator` keeps its `messages` table for every import and overrides
the check for an `ast.Import` naming `math` or an `ast.ImportFrom` from
`math`, answering the `Math` sentence instead.
