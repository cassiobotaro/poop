# Proposal

## Why

A POOP program that wants a priority queue, or the k smallest elements of a
collection without sorting all of it, writes a heap by hand, and
`import heapq` is refused (ADR 9).

The project owner asked for Python's `heapq` module under the rules set for
`Math` (ADR 94): the module is an injected class, its constants are
attributes, and a message lives on a POOP type only when Python has a builtin
or a method of that type behind it. Python's `list` has no `heappush`, so the
functions live on `Heapq` alone.

## What Changes

- **`Heapq` is injected into every program**, beside the other injected
  classes, and has no instances: `Heapq()` answers `Heapq has no instances —
  send its functions to the class, as in Heapq.nsmallest(2, [3, 1, 2])`.
- **Every function of Python 3.15's `heapq` is a message of `Heapq`**, under
  its own name and with its own parameters: `heappush`, `heappop`, `heapify`,
  `heapreplace`, `heappushpop`, their `_max` twins (`heappush_max`,
  `heappop_max`, `heapify_max`, `heapreplace_max`, `heappushpop_max`),
  `nlargest`, `nsmallest` and `merge`.
- **The heap is a POOP `list`, changed in place**, as Python's is: after
  `Heapq.heappush(heap, 3)` the program's own `heap` holds `3`. The mutating
  functions answer `None` or the element they took out, as Python's do.
- **`key=` is a block** on `nlargest`, `nsmallest` and `merge`, and `merge`
  takes `reverse=` too.
- **`merge` answers a lazy iterator**, `merge`, as Python answers a generator.
- **A wrong kind is refused in POOP's words** (`#heappush expects a list, got
  a tuple`); an empty heap raises `IndexError: index out of range`, as in
  Python.
- **`import heapq` is told where heapq is**: `import is forbidden — heapq is
  already in scope as Heapq, as in Heapq.nsmallest(2, [3, 1, 2])`. Every other
  import's sentence lists `Heapq`.
- **New ADR 106.**
- **Docs**: `README.md` (a *Heapq* section), `MIGRATION.md` (the import row, a
  `heapq` section and a `Heapq` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `heapq-type`: the injected `Heapq` class and its functions.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Heapq`, and `import heapq` names
  `Heapq`.

## Impact

- Code: `poop/types/heapq_.py`, `poop/transformers/heapq_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_heapq.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0106-*.md`.

## Out of scope

- **Messages on `list`.** `xs.heappush(3)` has no Python method behind it.
- **A heap that is not a `list`.** Python's `heapq` refuses one too.
