# 115. Csv is an injected class mirroring the csv module

Date: 2026-12-08

## Status

Accepted

Amended by [303. What a subclass overrides is what its module uses](0303-what-a-subclass-overrides-is-what-its-module-uses.md)

## Context

ADRs 94, 95, 96, 99, 100 and 104 made `Math`, `Random`, `Statistics`, `Re`, `Json` and `Textwrap` injected classes mirroring Python's modules; every other module is its own decision. A POOP program that reads or writes comma-separated values splits and joins the text by hand, which gets quoting wrong, and `import csv` is refused (ADR 9).

The project owner asked for `csv` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `str` and `list` have no `csv` method, so nothing of `csv` is a message of the data.

`csv` reads from any iterable of lines and writes to any object with a `write` method. Python programs hand it a file; POOP had no files when this change began, and a `Path` type with a `File` that `open` answers was being added beside it.

The project owner also ruled, while this change was open, that what Python holds as a data attribute or a property is an attribute in POOP too, not a message (ADR 114).

## Decision

`Csv` is injected into every program beside the other mirrored modules. It has no instances.

Every name in Python 3.15's `csv.__all__` is reachable on it under that name:

- The six `QUOTE_*` constants are attributes: `Csv.QUOTE_ALL`.
- `reader`, `writer`, `register_dialect`, `unregister_dialect`, `get_dialect`, `list_dialects` and `field_size_limit` are messages of the class, with `csv`'s parameters: `Csv.reader(lines, delimiter=";")`. A dialect is passed as a `Dialect`, a dialect class or a registered name, as in Python.
- `Csv.reader` reads any POOP collection of `str` lines: a `list`, a `File` opened in text mode, a generator of the program's own. It answers a `reader`, an iterator of `list`s of `str`, so every collection message works on it. `Csv.writer` writes to any object that answers `write`, sending it each line as a `str`; `writerow` answers what `write` answered.
- `DictReader`, `DictWriter`, `Sniffer`, `Dialect`, `excel`, `excel_tab` and `unix_dialect` are POOP classes on `Csv`, with Python's parameters and methods. `Error` is the mirror of `csv.Error`, caught as `Csv.Error`.
- A dialect's eight settings are passed to its constructor as keywords: `Csv.excel(delimiter=";")` is Python's `class D(csv.excel): delimiter = ";"`, since POOP has no class attributes to override. `Csv.Dialect` takes no defaults, as Python's base has none. The settings are read-only attributes, as on the dialect object `csv` validates.
- What Python's objects hold as data attributes is an attribute in POOP: `reader.line_num`, `reader.dialect`, `DictReader.fieldnames`, `restkey` and `restval`, `DictWriter.fieldnames`, `restval` and `extrasaction`, `Sniffer.preferred`. Each is assignable where Python's is, read-only where Python's is.

Refusals follow ADR 38: a wrong kind in POOP's words (`#reader reads lines of str, got a bytes — open the file in text mode`, `#reader has no setting named delimit`), a wrong value in `csv`'s own sentence, raised as `Csv.Error` where `csv` raises `csv.Error` (`unexpected end of data`, `unknown dialect`).

## Consequences

- `import csv` is answered with `import is forbidden — csv is already in scope as Csv, as in Csv.reader(["a,b", "1,2"])`. The general sentence lists `Csv` among the injected names.
- A program's own class named `Csv` is refused as a shadow of an injected name.
- Reading and writing CSV text works with no file at all: from a `list` of lines, and to an object of the program's own class that answers `write`. With `Path`, the same messages work on a file.
- `register_dialect` changes a table shared by every program the interpreter runs, as it does in a Python process.
- A name a later Python adds to `csv.__all__`, or a setting it adds to a dialect, fails `tests/test_types/test_csv.py` until POOP answers it.
