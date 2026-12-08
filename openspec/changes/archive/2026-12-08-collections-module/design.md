# Design

The decision, its alternatives and its consequences are ADR 114
(`doc/adr/0114-collections-is-injected-as-the-names-a-program-imports-from-it.md`).
This file keeps what is specific to the change.

## 1. A native payload wherever one carries the behavior

- `OrderedDict` and `defaultdict` subclass `Dict` and hold a native
  `collections.OrderedDict` or `collections.defaultdict` in `_data`, so
  `_MappingMixin`'s read side, `move_to_end`, order-sensitive equality and
  `__missing__` are CPython's. Each overrides `_wrapping`, `copy`, `|` and the
  reflected `|` so that what they answer keeps their kind.
- `deque` holds a native `collections.deque` in `_items` and shares `List`'s
  mixins; it gets a `deque_iterator`.
- `ChainMap` subclasses `_MappingMixin`; its `_data` is a property building a
  native `ChainMap` over its mappings' payloads, so every read is live. Writes
  go to the first mapping's payload, refused unless it is a `dict`.

## 2. Counter crosses its counts

`Counter` subclasses `Dict` with POOP counts in a plain dict. Each counting
message builds a `collections.Counter` of native counts, applies the native
operation and writes the answer back in place, since a POOP `Int` does not add
to the native `int` `collections.Counter` adds to it.

## 3. namedtuple

`namedtuple` lets `collections.namedtuple` check the names (and `rename`
them), then builds a subclass of a private `Tuple` subclass through
`PoopMeta`: one property per field, an `__init__` with the real signature, and
`fields` and `field_defaults` as class attributes. A field named after any
public name of that base is refused.

## 4. Injection

`poop/transformers/collections_.py` holds `NAMESPACE` with the six names, in
`_BINDING_SOURCES`, which also reserves them against shadowing. `no_import`
answers `import collections` with its own sentence.
