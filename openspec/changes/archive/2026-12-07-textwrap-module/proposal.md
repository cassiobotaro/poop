# Proposal

## Why

A POOP program cannot wrap a paragraph, shorten a line or indent a block of
text without writing it by hand, and `import textwrap` is refused (ADR 9).

The project owner asked for Python's `textwrap` module under the rules set for
`Math` (ADR 94): the module is an injected class, its constants are
attributes, and a message lives on a POOP type only when Python has a builtin
or a method of that type behind it. Python's `str` has no `wrap` or `dedent`,
so the functions live on `Textwrap` alone.

## What Changes

- **`Textwrap` is injected into every program**, beside `Try`, `With`,
  `Async`, `AsyncWith`, `Math`, `Random`, `Statistics`, `Json` and `Re`, and has no
  instances: `Textwrap()` answers `Textwrap has no instances — send its
  functions to the class, as in Textwrap.fill("some text", width=40)`.
- **Every function of Python 3.15's `textwrap` is a message of `Textwrap`**,
  under its own name and with its own parameters: `wrap`, `fill`, `shorten`,
  `dedent` and `indent`. `wrap`, `fill` and `shorten` take `TextWrapper`'s
  settings as keywords. `wrap` answers a `list` of `str`s, the rest a `str`.
- **`indent`'s predicate is a block** that receives each line.
- **`Textwrap.TextWrapper` is a POOP class** with Python's parameters, the
  messages `wrap` and `fill`, and its thirteen settings as messages
  (`w.width()`), fixed when it is made.
- **A wrong kind is refused in POOP's words**; a wrong value raises
  `ValueError` with `textwrap`'s own sentence.
- **`import textwrap` is told where textwrap is**: `import is forbidden —
  textwrap is already in scope as Textwrap, as in Textwrap.fill("some text",
  width=40)`. Every other import's sentence lists `Textwrap`.
- **New ADR 104** (97 to 103 are taken by the concurrent decimal, fractions,
  re, json, datetime, string and enum changes).
- **Docs**: `README.md` (a *Textwrap* section), `MIGRATION.md` (the import
  row, a `textwrap` section and a `Textwrap` reference), `AGENTS.md` (ten
  user-facing names).

## Capabilities

### New Capabilities
- `textwrap-type`: the injected `Textwrap` class and its functions.
- `text-wrapper-type`: `Textwrap.TextWrapper`.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Textwrap`, and `import textwrap`
  names `Textwrap`.

## Impact

- Code: `poop/types/textwrap_.py`, `poop/types/text_wrapper.py`,
  `poop/transformers/textwrap_.py`, `poop/transformers/_registry.py`,
  `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_textwrap.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0104-*.md`.

## Out of scope

- **Messages on `str`.** `"text".wrap(20)` has no Python method behind it.
- **Reassigning a `TextWrapper`'s settings.** A different setting is a new
  wrapper (ADR 104).
