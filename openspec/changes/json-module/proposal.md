# Proposal

## Why

A POOP program cannot read or write JSON. `import json` is refused (ADR 9),
and no POOP type answers a JSON text. ADRs 94 and 95 mirrored `math` and
`random` as injected classes and left each further module to its own
decision. The project owner asked for `json` next, built the same way: an
injected class named after the module, whose functions are class-side
messages under Python's names and parameters.

## What Changes

- **`Json` is injected into every program**, beside `Try`, `With`, `Async`,
  `AsyncWith`, `Math` and `Random`, and has no instances: `Json()` answers
  `Json has no instances — send its functions to the class, as in
  Json.dumps([1, 2])`.
- **`Json.dumps` and `Json.loads` mirror `json.dumps` and `json.loads`**,
  under their own names and with their own keyword parameters, except `cls`
  and `**kw`, which exist to pass a `JSONEncoder` or `JSONDecoder` subclass.
  `dumps` takes POOP values and answers a `str`; `loads` takes a `str`, a
  `bytes` or a `bytearray` and answers POOP values: a `dict`, a `list`, a
  `str`, an `int`, a `float`, a `bool` or `none`.
- **The hooks are blocks.** `default`, `object_hook`, `object_pairs_hook`,
  `array_hook`, `parse_float`, `parse_int` and `parse_constant` take a block,
  which receives and answers POOP values.
- **No file I/O.** `json.dump` and `json.load` write to and read from a file
  object, and POOP has no file I/O (ADR 9's companion rule in `AGENTS.md`),
  so they are not mirrored. Nor are `JSONEncoder` and `JSONDecoder`: `Json`
  has no instances, so it cannot stand for a class a program subclasses.
- **No message on the types.** Python's `str`, `dict` and `list` have no JSON
  method, so by ADR 94's rule nothing is added to them.
- **Refusals**: a wrong kind of argument in POOP's words (`#dumps's indent
  must be none, an int or a str, got a float`); a value `json` cannot encode
  in `json`'s sentence with POOP's type name (`Object of type set is not JSON
  serializable`); a malformed text in `json`'s sentence, raised as
  `ValueError`, of which Python's `JSONDecodeError` is a subclass (`Expecting
  value: line 1 column 1 (char 0)`).
- **`import json` is told where json is**: `import is forbidden — json is
  already in scope as Json, as in Json.dumps([1, 2])`. Every other import's
  sentence lists `Json` among the injected names.
- **New ADR 100.**
- **Docs**: `README.md` (a short *Json* section), `MIGRATION.md` (the import
  row and a `Json` section), `AGENTS.md` (the injected names), and a new
  example.

## Capabilities

### New Capabilities
- `json-type`: the injected `Json` class, its two functions, what each
  answers and what each refuses.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Json`, and `import json` names
  `Json`.

## Impact

- Code: `poop/types/json_.py` (new), `poop/transformers/json_.py` (its
  namespace), `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_json.py` (new),
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Examples: `examples/idiomatic/json_roundtrip.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0100-*.md`.
- Shares the injected-name lists with the concurrent `statistics`, `decimal`,
  `fractions`, `re` and `datetime` changes: whichever merges later rebases
  and adds its name.

## Out of scope

- **`json.dump` and `json.load`**: file objects; POOP has no file I/O.
- **`JSONEncoder`, `JSONDecoder` and `cls=`**: classes a program
  instantiates or subclasses.
- **`JSONDecodeError` as its own class**: a malformed text raises
  `ValueError`, which catches `JSONDecodeError` in Python too.
- **`detect_encoding` and the submodules** (`decoder`, `encoder`,
  `scanner`): undocumented or internal.
