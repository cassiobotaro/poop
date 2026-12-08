## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, dataclass, field, KW_ONLY, InitVar, Dataclasses) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, dataclass, field, KW_ONLY, InitVar, Dataclasses) are already in scope`

## ADDED Requirements

### Requirement: Importing dataclasses names its injected names
The validator SHALL refuse an import of `dataclasses`, or of a name from it,
with a sentence that names the five injected names.

#### Scenario: import dataclasses
- **WHEN** a program contains `import dataclasses`
- **THEN** validation fails with `import is forbidden — dataclasses is already in scope as dataclass, field, KW_ONLY, InitVar and Dataclasses, as in @dataclass over class Point(Object)`

#### Scenario: from dataclasses import dataclass
- **WHEN** a program contains `from dataclasses import dataclass, field`
- **THEN** validation fails with `import is forbidden — dataclasses is already in scope as dataclass, field, KW_ONLY, InitVar and Dataclasses, as in @dataclass over class Point(Object)`
