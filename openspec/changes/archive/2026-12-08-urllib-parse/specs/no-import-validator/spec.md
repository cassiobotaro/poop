## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, Zlib, Csv, Urllib) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, Zlib, Csv, Urllib) are already in scope`

## ADDED Requirements

### Requirement: Importing urllib names Urllib
The validator SHALL refuse an import of `urllib`, of one of its modules, or
of a name from either, with a sentence that names `Urllib`.

#### Scenario: import urllib.parse
- **WHEN** a program contains `import urllib.parse`
- **THEN** validation fails with `import is forbidden — urllib is already in scope as Urllib, as in Urllib.parse.quote("a b")`

#### Scenario: from urllib.parse import quote
- **WHEN** a program contains `from urllib.parse import quote`
- **THEN** validation fails with `import is forbidden — urllib is already in scope as Urllib, as in Urllib.parse.quote("a b")`
