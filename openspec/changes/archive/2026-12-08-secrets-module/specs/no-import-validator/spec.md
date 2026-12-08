## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Secrets) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Enum, IntEnum, StrEnum, Flag, IntFlag, auto, Secrets) are already in scope`

## ADDED Requirements

### Requirement: Importing secrets names Secrets
The validator SHALL refuse an import of `secrets`, or of a name from it,
with a sentence that names `Secrets`.

#### Scenario: import secrets
- **WHEN** a program contains `import secrets`
- **THEN** validation fails with `import is forbidden — secrets is already in scope as Secrets, as in Secrets.token_hex(16)`

#### Scenario: from secrets import token_hex
- **WHEN** a program contains `from secrets import token_hex`
- **THEN** validation fails with `import is forbidden — secrets is already in scope as Secrets, as in Secrets.token_hex(16)`
