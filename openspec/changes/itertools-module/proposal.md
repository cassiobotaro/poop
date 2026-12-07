# Proposal

## Why

A POOP program cannot reach `itertools`. `import itertools` is refused
(ADR 9), and the collection protocol covers only part of it: `map`, `filter`,
`filter_false`, `zip`, `enumerate` and `reduce`. A product, a sliding pair, a
running total or a run of groups is written by hand. ADRs 94 to 100 mirror
`math`, `random`, `statistics`, `json` and `re` and leave every other module to
its own decision. The project owner asked for `itertools` next, under the rules
set for those: a module's constants are attributes, and a POOP type answers a
message only when Python's own type has the equivalent builtin or method.
Python's `list` has no `product` or `pairwise`, so the functions stay on the
module.

## What Changes

- **`Itertools` is injected into every program**, beside the other mirrored
  modules, and has no instances: `Itertools()` answers `Itertools has no
  instances — send its functions to the class, as in Itertools.count(1)`.
- **Every public name of Python 3.15's `itertools` is reachable on it** under
  its own name and with its own parameters: `accumulate`, `batched`, `chain`
  (and `chain.from_iterable`), `combinations`,
  `combinations_with_replacement`, `compress`, `count`, `cycle`, `dropwhile`,
  `filterfalse`, `groupby`, `islice`, `pairwise`, `permutations`, `product`,
  `repeat`, `starmap`, `takewhile`, `tee` and `zip_longest`.
- **Each answers a lazy, one-shot POOP iterator**, as Python's do, in the
  family of `map` and `zip` (ADRs 23 and 30): it answers `next`, `has_next`,
  `iter` and the whole collection protocol (`do`, `map`, `filter`, `sum`,
  ...), and a constructor materialises it: `list(Itertools.pairwise(xs))`.
  Each is named after Python's class: `Itertools.count().class_name()` is
  `count`. A tuple Python yields is a POOP `tuple`; a number `count` yields is
  a POOP number.
- **Blocks take Python's function slots**: `key=` of `groupby`, the predicate
  of `takewhile`, `dropwhile` and `filterfalse`, the function of `accumulate`
  and `starmap`. A non-block there is refused in POOP's words, and a block
  that raises `StopIteration` is reported as `map`'s is instead of ending the
  iterator early.
- **The infinite ones (`count`, `cycle`, `repeat` without `times`) do not hang
  the REPL**: an iterator prints as `<count>`, without walking it, as `<map>`
  does.
- **Refusals**: a wrong kind in POOP's words (`#count's start must be a number,
  got a str`, `#islice expects a collection, got an int`); a wrong value raised as
  its mirror with `itertools`'s sentence where that sentence names no call or
  operator (`r cannot be negative`), reworded where it does
  (`batched is strict: the last batch is incomplete`).
- **Nothing is added to the collections**, and nothing is taken away:
  `filter_false`, `zip` and `map` with a block of several parameters stay as
  they are, and ADR 105 records where they overlap `itertools`.
- **`import itertools` is told where it is**: `import is forbidden — itertools
  is already in scope as Itertools, as in Itertools.count(1)`. Every other
  import's sentence lists `Itertools`.
- **New ADR 105.**
- **Docs**: `README.md` (an *Itertools* section), `MIGRATION.md` (the import
  row and an `Itertools` section), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `itertools-type`: the injected `Itertools` class and the iterators it
  answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Itertools`, and `import
  itertools` names it.

## Impact

- Code: `poop/types/itertools_.py` (new), `poop/transformers/itertools_.py`
  (its namespace), `poop/transformers/_registry.py`,
  `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_itertools.py` (new),
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_iterator_protocol.py`, `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0105-*.md`.
- Runs beside the changes adding `decimal`, `fractions`, `datetime`,
  `string`, `textwrap`, `enum`, `heapq`, `bisect`, `uuid`, `hashlib` and
  `base64`, which touch the same lists; whichever merges later rebases and
  appends its name.

## Out of scope

- **Python's reprs** (`count(5)`, `repeat('a', 3)`): every POOP iterator
  prints as `<name>`, and `count`'s repr would be the only one that shows its
  state.
- **`copy`, `__reduce__` and `__setstate__`** of the iterators, and `tee`'s
  `__copy__`: POOP has no `copy` module.
- **Any `itertools` message on a collection.**
