## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone) are already in scope`

## ADDED Requirements

### Requirement: Importing datetime names its types
The validator SHALL refuse an import of `datetime`, or of a name from it, with
a sentence that names the five injected types.

#### Scenario: import datetime
- **WHEN** a program contains `import datetime`
- **THEN** validation fails with `import is forbidden — datetime's types are already in scope as Date, Time, DateTime, TimeDelta and TimeZone, as in Date.today()`

#### Scenario: from datetime import date
- **WHEN** a program contains `from datetime import date`
- **THEN** validation fails with `import is forbidden — datetime's types are already in scope as Date, Time, DateTime, TimeDelta and TimeZone, as in Date.today()`
