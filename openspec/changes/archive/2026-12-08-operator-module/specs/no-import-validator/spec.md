## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Operator) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Heapq, Itertools, Bisect, Operator) are already in scope`

## ADDED Requirements

### Requirement: Importing operator names Operator
The validator SHALL refuse an import of `operator`, or of a name from it, with
a sentence that names `Operator`.

#### Scenario: import operator
- **WHEN** a program contains `import operator`
- **THEN** validation fails with `import is forbidden — operator is already in scope as Operator, as in Operator.add(1, 2)`

#### Scenario: from operator import itemgetter
- **WHEN** a program contains `from operator import itemgetter`
- **THEN** validation fails with `import is forbidden — operator is already in scope as Operator, as in Operator.add(1, 2)`
