# Proposal

## Why

A POOP program that reads or writes comma-separated values splits and joins
the text by hand, which gets quoting wrong, and `import csv` is refused
(ADR 9).

The project owner asked for Python's `csv` module under the rules set for
`Math` (ADR 94): the module is an injected class, its constants are
attributes, and a message lives on a POOP type only when Python has a builtin
or a method of that type behind it. Python's `str` and `list` have no `csv`
method, so everything lives on `Csv`. While the change was open the owner
also ruled that what Python holds as a data attribute is an attribute in
POOP, not a message.

## What Changes

- **`Csv` is injected into every program** and has no instances: `Csv()`
  answers `Csv has no instances — send its functions to the class, as in
  Csv.reader(["a,b", "1,2"])`.
- **Every name of Python 3.15's `csv.__all__` is on `Csv`**: the six
  `QUOTE_*` constants as `int` attributes; `reader`, `writer`,
  `register_dialect`, `unregister_dialect`, `get_dialect`, `list_dialects`
  and `field_size_limit` as messages with `csv`'s parameters; `DictReader`,
  `DictWriter`, `Sniffer`, `Dialect`, `excel`, `excel_tab`, `unix_dialect`
  and `Error` as classes.
- **A reader reads any POOP collection of `str` lines** (a `list`, a `File`)
  and is an iterator of `list`s of `str`. **A writer writes to any object that
  answers `write`**, sending each line as a `str`.
- **A dialect is made with keywords**: `Csv.excel(delimiter=";")` stands for
  Python's subclass that overrides `delimiter`.
- **Data attributes are attributes**: `reader.line_num`, `reader.dialect`,
  `DictReader.fieldnames`, `restkey`, `restval`, `DictWriter.fieldnames`,
  `restval`, `extrasaction`, `Sniffer.preferred` and a dialect's eight
  settings; assignable where Python's are.
- **A wrong kind is refused in POOP's words**; a wrong value raises `csv`'s
  own sentence, as `Csv.Error` where `csv` raises `csv.Error`.
- **`import csv` is told where csv is**. Every other import's sentence lists
  `Csv`.
- **New ADR 116** (101 to 115 are taken by the concurrent module changes).
- **Docs**: `README.md` (a *Csv* section), `MIGRATION.md` (the import row, a
  `csv` section and a `Csv` reference), `AGENTS.md` (twenty names).

## Capabilities

### New Capabilities
- `csv-type`: the injected `Csv` class, its constants and functions.
- `csv-dialect-type`: `Csv.Dialect`, its three named dialects and `Csv.Sniffer`.
- `csv-rows-type`: the reader and writer `Csv` answers, `DictReader` and
  `DictWriter`.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Csv`, and `import csv` names `Csv`.

## Impact

- Code: `poop/types/csv_.py`, `poop/types/csv_dialect.py`,
  `poop/types/csv_rows.py`, `poop/transformers/csv_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_csv.py`, `test_no_import.py`,
  `test_namespace.py`, `test_no_python_wording.py`,
  `test_iterator_protocol.py`, `test_cloak.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0116-*.md`.

## Out of scope

- **Opening a file.** `Path` and `File` are their own change; `Csv` reads and
  writes them through iteration and `write`, as `csv` does.
- **Subclassing a dialect.** A dialect's settings are constructor keywords.
