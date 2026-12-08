# Proposal

## Why

A POOP program that writes a page or a fragment of one cannot escape the text
it puts between tags: replacing `<` by hand misses `&` and the quotes, and
`import html` is refused (ADR 9).

The project owner asked for Python's `html` module under the rules set for
`Math` (ADR 94) and amended by ADR 115: the module is an injected class, what
is an attribute in Python is an attribute in POOP, and a message lives on a
POOP type only when Python has a method of that type behind it. Python's `str`
has no `escape`, so both functions live on `Html` alone.

## What Changes

- **`Html` is injected into every program**, beside the other mirrored
  modules, and has no instances: `Html()` answers `Html has no instances —
  send its functions to the class, as in Html.escape("<b>")`.
- **`escape` and `unescape` are messages of `Html`**, with `html`'s
  parameters, answering a `str`.
- **`quote` is a `bool`**: POOP has no truthiness, so `quote=1` is refused, as
  a flag of `Json.dumps` is.
- **`html.parser` and `html.entities` are left out.**
- **`import html` is told where html is**: `import is forbidden — html is
  already in scope as Html, as in Html.escape("<b>")`. Every other import's
  sentence lists `Html`.
- **New ADR 150** (numbers up to 147 are taken or reserved by the concurrent
  module changes).
- **Docs**: `README.md` (an *Html* section), `MIGRATION.md` (the import row,
  an `html` section and an `Html` reference), `AGENTS.md` (the injected
  names).

## Capabilities

### New Capabilities
- `html-type`: the injected `Html` class and its functions.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Html`, and `import html` names
  `Html`.

## Impact

- Code: `poop/types/html_.py`, `poop/transformers/html_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_html.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0150-*.md`.

## Out of scope

- **`html.parser.HTMLParser`**, a class a program subclasses and feeds, and
  the entity tables of `html.entities`.
- **Messages on `str`.** `"<b>".escape()` has no Python method behind it.
