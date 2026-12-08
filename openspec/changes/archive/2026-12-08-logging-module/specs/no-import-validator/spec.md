## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, Zlib, Csv, Logging) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, Zlib, Csv, Logging) are already in scope`

## ADDED Requirements

### Requirement: Importing logging names Logging
The validator SHALL refuse an import of `logging`, of a name from it, or of a
submodule of it, with a sentence that names `Logging`.

#### Scenario: import logging
- **WHEN** a program contains `import logging`
- **THEN** validation fails with `import is forbidden — logging is already in scope as Logging, as in Logging.getLogger("app")`

#### Scenario: import logging.handlers
- **WHEN** a program contains `import logging.handlers`
- **THEN** validation fails with `import is forbidden — logging is already in scope as Logging, as in Logging.getLogger("app")`
