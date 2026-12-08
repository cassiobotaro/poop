# Proposal

## Why

A POOP program that orders build steps, the tasks of a plan or modules that
import one another writes a depth-first search by hand, and `import graphlib`
is refused (ADR 9).

The project owner asked for Python's `graphlib` module under the rules set
for `Math` (ADR 94) and amended by ADR 115: the module is an injected class,
what is an attribute in Python is an attribute in POOP, and a message lives on
a POOP type only when Python has a method of that type behind it.
`TopologicalSorter` is a POOP type.

## What Changes

- **`Graphlib` is injected into every program**, beside the other mirrored
  modules, and has no instances. `TopologicalSorter` and `CycleError` are
  attributes of it.
- **`TopologicalSorter` is a POOP type** wrapping the native sorter:
  `add`, `prepare`, `is_active`, `done`, `get_ready` and `static_order` are
  its messages. A node is the POOP object the program gave. `static_order`
  answers a one-shot `static_order` iterator.
- **`Graphlib.CycleError` is a `ValueError` mirror** whose message carries
  the cycle: `nodes are in a cycle: ['a', 'b', 'a']`.
- **`graphlib`'s refusals name the methods as messages**:
  `#prepare must be sent first`.
- **`import graphlib` is told where graphlib is**. Every other import's
  sentence lists `Graphlib`.
- **New ADR 152.**
- **Docs**: `README.md` (a *Graphlib* section), `MIGRATION.md` (the import
  row, a `graphlib` section and a `Graphlib` reference), `AGENTS.md` (the
  injected names).

## Capabilities

### New Capabilities
- `graphlib-type`: the injected `Graphlib` class, `TopologicalSorter` and
  `CycleError`.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Graphlib`, and `import graphlib`
  names `Graphlib`.

## Impact

- Code: `poop/types/graphlib_.py`, `poop/transformers/graphlib_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_graphlib.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0152-*.md`.

## Out of scope

- **`bool(ts)`**: POOP has no truthiness; `is_active` is the message.
- **`err.args`**: a caught error answers `message`, which carries the cycle.
