## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, Zlib, Csv, dataclass, field, KW_ONLY, InitVar, Dataclasses, Operator, Functools) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, Zlib, Csv, dataclass, field, KW_ONLY, InitVar, Dataclasses, Operator, Functools) are already in scope`

## ADDED Requirements

### Requirement: Importing functools names Functools
The validator SHALL refuse an import of `functools`, or of a name from it,
with a sentence that names `Functools`.

#### Scenario: import functools
- **WHEN** a program contains `import functools`
- **THEN** validation fails with `import is forbidden — functools is already in scope as Functools, as in Functools.reduce(lambda a, b: a + b, [1, 2, 3])`

#### Scenario: from functools import reduce
- **WHEN** a program contains `from functools import reduce`
- **THEN** validation fails with `import is forbidden — functools is already in scope as Functools, as in Functools.reduce(lambda a, b: a + b, [1, 2, 3])`
