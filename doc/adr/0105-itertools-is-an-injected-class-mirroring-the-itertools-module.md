# 105. Itertools is an injected class mirroring the itertools module

Date: 2026-12-07

## Status

Accepted

Amended by [345. What Python prints of a callable or a counter is printed in POOP](0345-what-python-prints-of-a-callable-or-a-counter-is-printed-in-poop.md)

## Context

A POOP program cannot reach `itertools`. `import itertools` is refused (ADR 9). ADRs 94 to 100 mirror `math`, `random`, `statistics`, `json` and `re` and leave every other module to its own decision.

The project owner asked for `itertools` under the rules set for those modules. A module's constants are attributes, as in Python. A POOP type answers a message only if Python's own type has the equivalent builtin or method. Python's `list` has no `product`, `pairwise` or `groupby`, so these functions cannot become messages of the collections.

The collection protocol already covers part of `itertools`, under names Python gives its builtins:

- `col.filter_false(block)` does what `itertools.filterfalse(block, col)` does. It predates the owner's rule and has no builtin behind it.
- `col.map(lambda a, b: …)` over pairs does what `itertools.starmap` does, because a block of n parameters takes the elements of one n-tuple (ADR 91).
- `col.zip(other)` is `zip`, which stops at the shortest. `itertools.zip_longest` pads instead.
- `[*a, *b]` and `a + b` join two collections, as `chain` does. Both answer a materialised collection, where `chain` answers a lazy one.

Every name in `itertools` is a class in CPython, except `tee`, which is a function. Each answers a lazy, one-shot iterator. `count`, `cycle` and `repeat` without `times` never end. `chain.from_iterable` is a class method.

## Decision

`Itertools` is injected into every program beside the other mirrored modules. It has no instances.

Every public name of Python 3.15's `itertools` is reachable on it under that name, with its parameters:

- Each name but `tee` is an attribute that holds a POOP class, cloaked under CPython's class name, as in Python. `Itertools.count(1)` builds a `count`, and `Itertools.chain.from_iterable(xs)` is a class-side message, as `Statistics.NormalDist.from_samples` is.
- `tee` is a message, `Itertools.tee(xs, n)`, and answers a `tuple` of `tee` iterators.
- Each iterator is a one-shot POOP iterator of the family ADR 30 describes. It answers `next`, `has_next`, `iter` and the collection protocol (`do`, `map`, `filter`, `sum`, …), and a constructor materialises it: `list(Itertools.pairwise(xs))`.
- The native iterator is built when the program calls the class, as Python builds it, so `product` reads its inputs at the call. A tuple Python yields arrives as a POOP `tuple`, and a number `count` yields as a POOP number. Elements of the program's own collections pass through unchanged.
- An iterator prints as `<count>`, as `map` prints `<map>`, without being walked. So the REPL shows an infinite iterator and does not hang.
- A block goes wherever Python takes a function: `groupby`'s `key=`, the predicates of `takewhile`, `dropwhile` and `filterfalse` (which also takes `none`, as Python's does), and the functions of `accumulate` and `starmap`. A block that raises `StopIteration` is reported as `map` reports it (ADR 23). CPython's C iterators would otherwise read it as the end of the input and stop early, without a word.
- `groupby` answers pairs of a key and a `grouper`, and `tee` answers `tee`s. CPython names these two `_grouper` and `_tee`. POOP drops the underscore, because no class a program can hold answers a private name (ADR 15). Neither can be built by the program.

The collections gain no message and lose none. `filter_false`, `zip` and `map` keep their current behaviour beside the `Itertools` functions that overlap them.

Refusals follow ADR 38. A wrong kind is refused in POOP's words: `#cycle expects a collection, got an int`, `#count's start must be a number, got a str`. A wrong value raises its mirror. The mirror keeps `itertools`'s own sentence when that sentence names no call and no operator (`r cannot be negative`, `n must be at least one`). Otherwise POOP rewords it (ADR 44): `#islice's stop must be none or an int of at least 0`, `batched is strict: the last batch is incomplete`.

## Consequences

- `import itertools` is answered with `import is forbidden — itertools is already in scope as Itertools, as in Itertools.count(1)`. The general sentence lists `Itertools` among the injected names.
- A program's own class named `Itertools` is refused as a shadow of an injected name.
- A name a later Python adds to `itertools` fails `tests/test_types/test_itertools.py` until `Itertools` answers it.
- Materialising an infinite iterator hangs, as `list(itertools.count())` does in Python. The wording sweep in `tests/test_no_python_wording.py` cannot sample `count`, which it would walk forever, so `count`'s refusals are tested in `test_itertools.py`.
- The iterators print as `<name>`, not as Python's `count(5)` or `repeat('a', 3)`. Only some of Python's reprs show their state, and every POOP iterator prints the same way.
- POOP has two spellings for `filterfalse` and `starmap`: a message of the collection, and a function of `Itertools`. A later ADR may retire `filter_false`.
