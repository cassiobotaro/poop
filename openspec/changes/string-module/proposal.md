# Proposal

## Why

A POOP program cannot name the ASCII letters, the digits or the punctuation
characters without spelling them out, and cannot fill a `$who` template, and
`import string` is refused (ADR 9).

The project owner asked for Python's `string` module under the rules set for
`Math` (ADR 94): the module is an injected class, its constants are
attributes, and a message lives on a POOP type only when Python has a builtin
or a method of that type behind it. Python's `str` has no `capwords` and no
constants, so the module lives on the injected class alone.

## What Changes

- **`String` is injected into every program**, beside `Try`, `With`, `Async`,
  `AsyncWith`, `Math`, `Random` and `Statistics`, and has no instances:
  `String()` answers `String has no instances — send its functions to the
  class, as in String.capwords("hello world")`. It is the module, not the type
  of a string, which stays `str`.
- **The nine constants are attributes** holding Python's `str`:
  `ascii_letters`, `ascii_lowercase`, `ascii_uppercase`, `digits`,
  `hexdigits`, `octdigits`, `punctuation`, `printable`, `whitespace`.
- **`capwords` is a message of `String`**, with Python's parameters.
- **`String.Template` is a POOP class**: `substitute`, `safe_substitute`,
  `is_valid`, `get_identifiers` and `template()`; the class attributes
  `delimiter`, `idpattern`, `braceidpattern`, `flags` and `pattern`, changed
  in a subclass's body as in Python.
- **`String.Formatter` is a POOP class**: `format`, `vformat`, `parse`,
  `get_field`, `get_value`, `check_unused_args`, `format_field` and
  `convert_field`, each overridable by a subclass, as in Python.
- **`import string` is told where string is**: `import is forbidden — string
  is already in scope as String, as in String.capwords("hello world")`. Every
  other import's sentence lists `String`.
- **New ADR 102.**
- **Docs**: `README.md` (a *String* section), `MIGRATION.md` (the import row,
  a `string` section and a `String` reference), `AGENTS.md` (eight
  user-facing names).

## Capabilities

### New Capabilities
- `string-type`: the injected `String` class, its constants and `capwords`.
- `template-type`: `String.Template`.
- `formatter-type`: `String.Formatter`.

### Modified Capabilities
- `no-import-validator`: the sentence lists `String`, and `import string`
  names `String`.

## Impact

- Code: `poop/types/string_.py`, `poop/types/template.py`,
  `poop/types/formatter.py`, `poop/types/string.py` (the field refusal is
  shared), `poop/transformers/string_.py`, `poop/transformers/_registry.py`,
  `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_string_module.py`,
  `tests/test_types/test_template.py`, `tests/test_types/test_formatter.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0102-*.md`.

## Out of scope

- **`string.templatelib`**, the submodule behind t-strings: POOP refuses
  f-strings, and t-strings with them.
- **A compiled pattern.** `Template.pattern` answers its source `str` and
  `flags` an `int`.
- **Messages on `str`.** `"a b".capwords()` has no Python method behind it.
