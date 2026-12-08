## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Glob) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Glob) are already in scope`

## ADDED Requirements

### Requirement: Importing glob names Glob
The validator SHALL refuse an import of `glob`, or of a name from it, with a
sentence that names `Glob`.

#### Scenario: import glob
- **WHEN** a program contains `import glob`
- **THEN** validation fails with `import is forbidden — glob is already in scope as Glob, as in Glob.glob("*.txt")`

#### Scenario: from glob import glob
- **WHEN** a program contains `from glob import glob`
- **THEN** validation fails with `import is forbidden — glob is already in scope as Glob, as in Glob.glob("*.txt")`
