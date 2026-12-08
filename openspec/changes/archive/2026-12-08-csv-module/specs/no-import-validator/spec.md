## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Csv) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Csv) are already in scope`

## ADDED Requirements

### Requirement: Importing csv names Csv
The validator SHALL refuse an import of `csv`, or of a name from it, with a
sentence that names `Csv`.

#### Scenario: import csv
- **WHEN** a program contains `import csv`
- **THEN** validation fails with `import is forbidden — csv is already in scope as Csv, as in Csv.reader(["a,b", "1,2"])`

#### Scenario: from csv import reader
- **WHEN** a program contains `from csv import reader`
- **THEN** validation fails with `import is forbidden — csv is already in scope as Csv, as in Csv.reader(["a,b", "1,2"])`
