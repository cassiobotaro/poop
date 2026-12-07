# Design

The decision, its alternatives and its consequences are ADR 105
(`doc/adr/0105-itertools-is-an-injected-class-mirroring-the-itertools-module.md`).
This file keeps what is specific to the change.

## 1. `Itertools` is built like `Statistics`

`poop/types/itertools_.py` holds a `@final` class
`Itertools(Object, name="Itertools")` with `__slots__ = ()` and a `__new__`
that refuses. `poop/transformers/itertools_.py` holds
`NAMESPACE = {"Itertools": Itertools}`, added to `_BINDING_SOURCES`.

## 2. Each name is a class, as in Python

`itertools.count` is a class in CPython, and so is every other name of the
module. `Itertools.count` is a POOP iterator class cloaked as `count`, bound
as a class attribute, so `Itertools.count(1)` builds one and
`Itertools.chain.from_iterable(xs)` is a class-side message, as
`Statistics.NormalDist.from_samples` is.

Each inherits `_IteratorBase`, the base of the one-shot iterators (ADR 30),
and so answers `next`, `has_next`, `iter` and `_IterableMixin`. The
constructor checks the arguments' kinds, builds the native `itertools`
iterator at once, as Python does (so `product` reads its inputs when it is
called), and hands `_IteratorBase` a generator that turns each native answer
into a POOP value on the way out: a `tuple` becomes `Tuple`, a number from
`count` goes through `to_poop`. The elements of the sources are POOP values
already and pass through as they are.

`groupby` answers pairs of a key and a `_grouper`, and `tee` a `tuple` of
`_tee`s; both are POOP iterators of the same family, cloaked under CPython's
names.

## 3. Blocks

A block slot is checked with `a_block` (or `a_key` for `groupby`'s optional
`key`) at construction, and wrapped so that a `StopIteration` it raises is
reworded as `_BlockView._call` rewords it: CPython's C iterators would read
it as the end of the input and stop early, without a word. `filterfalse`'s
predicate may be `none`, as in Python.

## 4. Refusals

Collections go through `a_collection`, counts and lengths through `an_int`
(an `islice` bound may be `none`), `count`'s start and step must be numbers.
`itertools`'s value refusals are raised as mirrors with their own sentence
when it names no call and no operator (`r cannot be negative`, `n must be at
least one`), and reworded otherwise: `islice`'s `Stop argument for islice()
must be None or an integer: 0 <= x <= sys.maxsize.` becomes `#islice's stop
must be none or an int of at least 0`; `batched(): incomplete batch` becomes
`batched is strict: the last batch is incomplete`; `n cannot be negative`
passes.
