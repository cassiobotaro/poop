## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Enum, IntEnum, StrEnum, Flag, IntFlag, auto) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Enum, IntEnum, StrEnum, Flag, IntFlag, auto) are already in scope`

## ADDED Requirements

### Requirement: Importing enum names the enum names
The validator SHALL refuse an import of `enum`, or of a name from it, with a
sentence that names the six injected enum names.

#### Scenario: import enum
- **WHEN** a program contains `import enum`
- **THEN** validation fails with `import is forbidden — enum is already in scope as Enum, IntEnum, StrEnum, Flag, IntFlag and auto, as in class Color(Enum)`

#### Scenario: from enum import Enum
- **WHEN** a program contains `from enum import Enum`
- **THEN** validation fails with `import is forbidden — enum is already in scope as Enum, IntEnum, StrEnum, Flag, IntFlag and auto, as in class Color(Enum)`
