## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, HTTPStatus, HTTPMethod) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Date, Time, DateTime, TimeDelta, TimeZone, Secrets, Path, Counter, deque, defaultdict, OrderedDict, namedtuple, ChainMap, Fnmatch, Glob, HTTPStatus, HTTPMethod) are already in scope`

## ADDED Requirements

### Requirement: Importing http names HTTPStatus and HTTPMethod
The validator SHALL refuse an import of `http`, of one of its submodules, or
of a name from either, with a sentence that names `HTTPStatus` and
`HTTPMethod`.

#### Scenario: from http import HTTPStatus
- **WHEN** a program contains `from http import HTTPStatus`
- **THEN** validation fails with `import is forbidden — http is already in scope as HTTPStatus and HTTPMethod, as in HTTPStatus.NOT_FOUND`

#### Scenario: import http.client
- **WHEN** a program contains `import http.client`
- **THEN** validation fails with `import is forbidden — http is already in scope as HTTPStatus and HTTPMethod, as in HTTPStatus.NOT_FOUND`
