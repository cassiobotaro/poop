## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Colorsys, Calendar, Unicodedata) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Colorsys, Calendar, Unicodedata) are already in scope`

## ADDED Requirements

### Requirement: Importing unicodedata names Unicodedata
The validator SHALL refuse an import of `unicodedata`, or of a name from it,
with a sentence that names `Unicodedata`.

#### Scenario: import unicodedata
- **WHEN** a program contains `import unicodedata`
- **THEN** validation fails with `import is forbidden — unicodedata is already in scope as Unicodedata, as in Unicodedata.name("é")`

#### Scenario: from unicodedata import name
- **WHEN** a program contains `from unicodedata import name`
- **THEN** validation fails with `import is forbidden — unicodedata is already in scope as Unicodedata, as in Unicodedata.name("é")`
