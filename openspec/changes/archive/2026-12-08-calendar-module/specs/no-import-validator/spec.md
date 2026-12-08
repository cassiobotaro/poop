## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Colorsys, Calendar) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Colorsys, Calendar) are already in scope`

## ADDED Requirements

### Requirement: Importing calendar names Calendar
The validator SHALL refuse an import of `calendar`, or of a name from it, with
a sentence that names `Calendar`.

#### Scenario: import calendar
- **WHEN** a program contains `import calendar`
- **THEN** validation fails with `import is forbidden — calendar is already in scope as Calendar, as in Calendar.isleap(2028)`

#### Scenario: from calendar import isleap
- **WHEN** a program contains `from calendar import isleap`
- **THEN** validation fails with `import is forbidden — calendar is already in scope as Calendar, as in Calendar.isleap(2028)`
