## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Zlib) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Zlib) are already in scope`

## ADDED Requirements

### Requirement: Importing zlib names Zlib
The validator SHALL refuse an import of `zlib`, or of a name from it, with a
sentence that names `Zlib`.

#### Scenario: import zlib
- **WHEN** a program contains `import zlib`
- **THEN** validation fails with `import is forbidden — zlib is already in scope as Zlib, as in Zlib.compress(b"data")`

#### Scenario: from zlib import compress
- **WHEN** a program contains `from zlib import compress`
- **THEN** validation fails with `import is forbidden — zlib is already in scope as Zlib, as in Zlib.compress(b"data")`
