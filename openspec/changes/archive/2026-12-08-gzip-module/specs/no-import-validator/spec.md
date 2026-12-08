## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Zlib, Gzip) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Zlib, Gzip) are already in scope`

## ADDED Requirements

### Requirement: Importing gzip names Gzip
The validator SHALL refuse an import of `gzip`, or of a name from it, with a
sentence that names `Gzip`.

#### Scenario: import gzip
- **WHEN** a program contains `import gzip`
- **THEN** validation fails with `import is forbidden — gzip is already in scope as Gzip, as in Gzip.compress(b"data")`

#### Scenario: from gzip import open
- **WHEN** a program contains `from gzip import open`
- **THEN** validation fails with `import is forbidden — gzip is already in scope as Gzip, as in Gzip.compress(b"data")`
