# Proposal

## Why

A POOP program has no way to count, to keep a queue with two ends, to fill a
dict on a missing key, or to name a tuple's fields: `import collections` is
refused (ADR 9). The project owner asked for Python's `collections` module.

## What Changes

- **`Counter`, `deque`, `defaultdict`, `OrderedDict`, `namedtuple` and
  `ChainMap` are injected into every program**, under Python's spelling, as
  ADR 103 injected the enum names.
- **Each is a POOP collection.** `Counter`, `defaultdict` and `OrderedDict` are
  `dict`s, `deque` a sequence, `ChainMap` a mapping, and a `namedtuple` class a
  `tuple`, so the collection messages work on all of them.
- **A named tuple's fields are attributes** (`p.x`), as the project owner
  chose, and so are `deque.maxlen`, `defaultdict.default_factory`,
  `ChainMap.maps` and `ChainMap.parents`.
- **A named tuple's helpers drop Python's underscore**: `make`, `replace`,
  `asdict`, `fields`, `field_defaults`. A field may not hide one of them or a
  message a tuple answers.
- **`import collections` names the six names.** Every other import's sentence
  lists them.
- **`dict | ChainMap` answers a `ChainMap`**, as in Python.
- **New ADR 114.**
- **Docs**: `README.md` (a *Collections* section), `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `collections-type`: the six injected names and what each answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists the collections names, and
  `import collections` names them.

## Impact

- Code: `poop/types/counter.py`, `deque.py`, `default_dict.py`,
  `ordered_dict.py`, `named_tuple.py`, `chain_map.py`, `dict.py`,
  `_mapping.py`; `poop/transformers/collections_.py`, `_registry.py`;
  `poop/validators/no_import.py`.
- Tests: one file per type under `tests/test_types/`, and
  `test_no_import.py`, `test_namespace.py`, `test_no_python_wording.py`,
  `test_iterator_protocol.py`, `test_cloak.py`, `test_recursion.py` (whose
  program named a class `Counter`).
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0114-*.md`.

## Out of scope

- **`UserDict`, `UserList` and `UserString`.** A program subclasses `dict`,
  `list` and `str` directly; the three exist in Python for a limitation POOP
  does not have.
- **`collections.abc`.** POOP has no protocol `isinstance` for a program to use
  them with.
- **`Counter`'s unary `+` and `-`.** `c + Counter()` answers the same counts.
- **`namedtuple`'s `module` keyword.** A POOP class has no module to name.
