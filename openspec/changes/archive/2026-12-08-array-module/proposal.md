# Proposal

## Why

A POOP program has no compact sequence of machine numbers: a `list` holds an
object per element, and there is no way to say "these are all 16-bit
integers" or to turn them into bytes and back. `import array` is refused
(ADR 9).

The project owner asked for Python's `array` module under the rules set for
`Math` (ADR 94) and for attributes (ADR 115): constants and Python's
attributes are attributes, and a message lives on a POOP type only when
Python has a method of that type behind it. `array.array` is to be a POOP type
with Python's methods that works with POOP's collection messages, and bytes in
and out are POOP's `bytes`.

## What Changes

- **`Array` is injected into every program.** It is Python's `array.array`:
  `Array("i", [1, 2, 3])` builds one from a collection, a byte-like, another
  array, or a `str` for `u` and `w`.
- **Every method of Python's `array.array` is a message** under its name and
  parameters, and `typecode` and `itemsize` are read-only attributes.
  `tofile` and `fromfile` take a `File` that `Path.open` opened in binary mode.
- **An array is a collection like `list`**: `len`, `at`, `at_put`, `slice`,
  `includes`, `reversed`, `iter`, `+`, `*`, `+=`, `*=`, `==` and `<`, and every
  collection message (`do`, `map`, `filter`, `reduce`, `sum`, `sorted`, …).
- **Elements are POOP values** (`int`, `float`, `complex`, one-character
  `str`) by the type code; `tobytes` answers a `bytes`.
- **The class holds the module**: `Array.typecodes` and `Array.ArrayType`.
- **The type is named `array`**, as Python names it, and prints as Python
  prints it.
- **A wrong kind is refused in POOP's words**, naming the message and the type
  code.
- **`import array` is told where array is**: `import is forbidden — array is
  already in scope as Array, as in Array("i", [1, 2])`. Every other import's
  sentence lists `Array`.
- **New ADR 146** (reserved beside `struct`'s 145; 0140 to 0143, 0147 and 0150
  to 0153 are reserved by concurrent changes).
- **Docs**: `README.md` (an *Array* section), `MIGRATION.md` (the import row,
  an `array` section and an `Array` reference), `AGENTS.md` (the injected
  names).

## Capabilities

### New Capabilities
- `array-type`: the injected `Array` type and its class side.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Array`, and `import array` names
  `Array`.

## Impact

- Code: `poop/types/array_.py`, `poop/transformers/array_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_array.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`, `tests/test_iterator_protocol.py`,
  `tests/test_python_attributes.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0146-*.md`.

## Out of scope

- **`copy`, `sort` and other `list` messages Python's array lacks.** An array
  answers `sorted` (a collection message) but has no in-place `sort`, as in
  Python.
- **`array._array_reconstructor`**, private in Python.
