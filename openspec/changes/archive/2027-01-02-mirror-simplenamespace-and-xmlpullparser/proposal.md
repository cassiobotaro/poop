# Proposal

## Why

Two names of modules POOP leaves out, whole or in part, have no substitute: an
object that holds what it is given, and a parser fed an XML document as it
arrives. ADR 286 closed the list of mirrored modules until the project owner
asks for more, and the project owner asked for `types.SimpleNamespace` and for
`ElementTree`'s `XMLPullParser`.

## What Changes

- **`SimpleNamespace` is injected into every program**, under Python's name.
  `Copy`, `Pickle` and `Pprint` take one as Python's modules do.
- **`import types` names it.**
- **`ElementTree` holds `XMLPullParser`.**
- **New ADRs 369 and 370.**
- **Docs**: `README.md`, `MIGRATION.md` and `doc/stdlib.md`.

## Capabilities

### New Capabilities
- `simple-namespace-type`: the injected `SimpleNamespace` class.

### Modified Capabilities
- `elementtree-type`: `ElementTree` answers `XMLPullParser`.
- `no-import-validator`: `import types` names `SimpleNamespace`.

## Impact

- Code: `poop/types/simple_namespace.py`, `elementtree_.py`, `pickle_.py` and
  `pprint_.py`, `poop/transformers/_injected.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_simple_namespace.py` and `test_elementtree.py`,
  and a program of each run in both languages in `tests/test_python_parity.py`.

## Out of scope

- The rest of `types`, which is the interpreter's own objects.
- `QName`, `XMLParser`, `TreeBuilder` and `C14NWriterTarget`, which were not
  asked for.
