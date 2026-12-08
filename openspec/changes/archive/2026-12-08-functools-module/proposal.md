# Proposal

## Why

A POOP program that folds without a start value, fixes the first arguments of
a block, sorts with a comparison, caches a recursive block or dispatches on
the class of an argument writes it by hand, and `import functools` is refused
(ADR 9).

The project owner asked for Python's `functools` under the rules set for
`Math` (ADR 94), with Python's attributes as attributes (ADR 115). The
decorators are reached by a call, which keeps ADR 18's rule that `@` takes
only `property`, `classmethod` and `staticmethod`.

## What Changes

- **`Functools` is injected into every program** and has no instances.
- **`reduce`, `cmp_to_key`, `cache`, `lru_cache` and `singledispatch` are
  messages of the class**; `partial` and `Placeholder` are attributes, as in
  Python.
- **A decorator is called on a block**: `Functools.cache(lambda n: …)`,
  `Functools.lru_cache(maxsize=32)(block)`, `Functools.singledispatch(block)`.
- **`partial`, `KeyWrapper`, `CacheInfo` and `singledispatch` keep Python's
  data as attributes**: `func`, `args`, `keywords`, `obj`, `hits`, `misses`,
  `maxsize`, `currsize`, `registry`.
- **Left out**: `cached_property`, `partialmethod`, `singledispatchmethod`,
  `total_ordering`, `wraps`, `update_wrapper`, `WRAPPER_ASSIGNMENTS` and
  `WRAPPER_UPDATES`.
- **`import functools` is told where functools is.** Every other import's
  sentence lists `Functools`.
- **New ADR 129.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `functools-type`: the injected `Functools` class and what its functions
  answer.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Functools`, and
  `import functools` names `Functools`.

## Impact

- Code: `poop/types/functools_.py`, `poop/transformers/functools_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_functools.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0129-*.md`.

## Out of scope

- **`@Functools.cache` and the other decorators in the `@` position.** That
  would supersede part of ADR 18.
- **Changing `xs.reduce(start, block)`.**
