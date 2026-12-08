# Design

The decision, its alternatives and its consequences are ADR 116
(`doc/adr/0116-csv-is-an-injected-class-mirroring-the-csv-module.md`).
This file keeps what is specific to the change.

## 1. `Csv` is built like `Textwrap`

`poop/types/csv_.py` holds a `@final` class `Csv(Object, name="Csv")` with
`__slots__ = ()`, a `__new__` that refuses, the six constants as `Int`
attributes, the classes as attributes and the functions as `@staticmethod`s.
`poop/transformers/csv_.py` holds `NAMESPACE = {"Csv": Csv}`, added to
`_BINDING_SOURCES`, which also reserves the name against shadowing.

## 2. Settings and dialects

`poop/types/csv_dialect.py` keeps the eight setting names in one tuple,
`SETTINGS`. `settings` guards the keywords a program wrote: the four text
settings as `str`, the three flags as `bool`, `quoting` as `int`; `none` is
passed as `None`, which is how `quotechar=None` says nothing is quoted. A name
outside the tuple is refused as `#reader has no setting named delimit`.
`native_dialect` turns a `Dialect`, a dialect class or a name into what `csv`
takes; absent is `"excel"`.

`Dialect.__init__` builds a native subclass of its base (`csv.Dialect`,
`csv.excel`, …) with the settings as class attributes, instantiates it so
`csv` validates it and raises `csv.Error` in its own words, and keeps the
validated `_csv.Dialect`. `Dialect._of` wraps one `csv` answers. The settings
are read-only properties. A dialect prints as its class name and the settings
that differ from that class's defaults; `Dialect`, which has none, prints all.

`answer` calls a native and raises `csv.Error` as `Csv.Error` (a
`module_mirror` under `Exception`), `TypeError` and `ValueError` as their
mirrors, and lets a POOP exception through.

## 3. Readers and writers

`poop/types/csv_rows.py`. `lines` guards the source as iterable and each line
as a `str` as it is read (a `bytes` line names text mode). `Reader` and
`DictReader` are `_IteratorBase`s over a generator that converts each native
row with `to_poop`, so every collection message works on them. `_Sink` is a
Python file over the target's `write`, passing each line as a `Str`;
`writerow` answers what `write` answered. A row is guarded as a collection
that is not a `str`, whose fields go through `to_python`. `DictWriter`'s row
must be a mapping.

Attributes follow Python: `line_num` and `dialect` read-only; `DictReader`'s
`fieldnames`, `restkey`, `restval` and `DictWriter`'s `fieldnames`,
`restval`, `extrasaction` and `Sniffer.preferred` assignable, each guarded.

## 4. `import csv`

`no_import`'s table of mirrored modules gains `csv` and its sentence.
