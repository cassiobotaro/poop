## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, Struct) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, Struct) are already in scope`

## ADDED Requirements

### Requirement: Importing struct names Struct
The validator SHALL refuse an import of `struct`, or of a name from it,
with a sentence that names `Struct`.

#### Scenario: import struct
- **WHEN** a program contains `import struct`
- **THEN** validation fails with `import is forbidden — struct is already in scope as Struct, as in Struct.pack(">I", 1)`

#### Scenario: from struct import pack
- **WHEN** a program contains `from struct import pack`
- **THEN** validation fails with `import is forbidden — struct is already in scope as Struct, as in Struct.pack(">I", 1)`
