# Proposal

## Why

A POOP program cannot read or write XML: `import xml` is refused (ADR 9), and
no POOP type answers a document. The project owner asked for Python's `xml`
package under the rules set for `Math` (ADR 94) and ADR 115: constants and
Python's attributes are attributes, and a message lives on a POOP type only
when Python's type has the method. `xml` is a package whose work is in
`xml.etree.ElementTree`, which Python programs import as `ET`.

## What Changes

- **`ElementTree` is injected into every program**, the class Python programs
  call `ET`, and has no instances.
- **Every name of `xml.etree.ElementTree.__all__` is reachable from it** but
  `QName`, `XMLParser`, `XMLPullParser`, `TreeBuilder` and
  `C14NWriterTarget`: `ElementTree.Element`, `ElementTree.ElementTree` and
  `ElementTree.ParseError` are types, the functions are messages.
- **`Element` is a POOP type** answering the methods of Python's `Element`;
  `tag`, `text`, `tail` and a live `attrib` are attributes, assigned as in
  Python, and it is a collection of its children (`len`, `at`, `at_put`,
  `do`, …).
- **Documents are read and written by name, `Path` or `File`**, as `Path`
  reaches the disk (ADR 111).
- **Hostile documents are refused as CPython refuses them**: the billion
  laughs answers `ParseError`, and an external entity is never fetched. Tests
  pin both.
- **`import xml…` is told where it is**: `import is forbidden —
  xml.etree.ElementTree is already in scope as ElementTree, as in
  ElementTree.fromstring("<a/>")`. Every other import's sentence lists
  `ElementTree`.
- **New ADR 190.**
- **Docs**: `README.md` (an *ElementTree* section), `MIGRATION.md` (the
  import row, a module section and an `ElementTree` reference), `AGENTS.md`.

## Capabilities

### New Capabilities
- `elementtree-type`: the injected `ElementTree` class, `Element` and the
  document type.

### Modified Capabilities
- `no-import-validator`: the sentence lists `ElementTree`, and an import from
  `xml` names it.

## Impact

- Code: `poop/types/elementtree_.py`, `poop/transformers/elementtree_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_elementtree.py`, `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`,
  `test_iterator_protocol.py`, `test_python_attributes.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0190-*.md`.

## Out of scope

- **`xml.dom.minidom` and `xml.sax`.** A DOM and a callback API, each its own
  decision.
- **`QName` and the parser and builder classes**, and the `parser` parameter
  that takes one.
