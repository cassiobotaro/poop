# Proposal

## Why

A POOP program that reads a `.gz` log or writes a compressed export has no way
to do it, and `import gzip` is refused (ADR 9). `Path` (ADR 111) gave POOP
files, and `Zlib` (ADR 125) gave it raw deflate streams; `gzip` joins the two.

The project owner asked for Python's `gzip` module under the rules set for
`Math` (ADR 94): the module is an injected class, and a message lives on a
POOP type only when Python has a builtin or a method of that type behind it.

## What Changes

- **`Gzip` is injected into every program** and has no instances.
- **`Gzip.compress` and `Gzip.decompress`** work on bytes, with `gzip`'s
  parameters.
- **`Gzip.open` answers a `File`**, the type `Path.open` answers, in binary or
  text mode; it takes a `str`, a `Path` or an open binary `File`.
- **`Gzip.BadGzipFile` is the mirror of `gzip.BadGzipFile`**, under `OSError`.
- **`GzipFile` has no POOP form**; `open` answers its instances.
- **`import gzip` is told where gzip is.** Every other import's sentence lists
  `Gzip`.
- **New ADR 126.**
- **Docs**: `README.md` (a *Gzip* section), `MIGRATION.md` (the import row, a
  `gzip` section and a `Gzip` reference), `AGENTS.md` (the injected names).

## Capabilities

### New Capabilities
- `gzip-type`: the injected `Gzip` class, its functions and its exception.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Gzip`, and `import gzip` names
  `Gzip`.

## Impact

- Code: `poop/types/gzip_.py`, `poop/transformers/gzip_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_gzip.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0126-*.md`.

## Out of scope

- **`GzipFile`.** `open` covers it; see ADR 126.
- **Messages on `bytes` or `File`.** Python's have no gzip method.
