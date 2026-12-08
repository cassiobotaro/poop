## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Tomllib) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Tomllib) are already in scope`

## ADDED Requirements

### Requirement: Importing tomllib names Tomllib
The validator SHALL refuse an import of `tomllib`, or of a name from it, with a
sentence that names `Tomllib`.

#### Scenario: import tomllib
- **WHEN** a program contains `import tomllib`
- **THEN** validation fails with `import is forbidden — tomllib is already in scope as Tomllib, as in Tomllib.loads('a = 1')`

#### Scenario: from tomllib import loads
- **WHEN** a program contains `from tomllib import loads`
- **THEN** validation fails with `import is forbidden — tomllib is already in scope as Tomllib, as in Tomllib.loads('a = 1')`
