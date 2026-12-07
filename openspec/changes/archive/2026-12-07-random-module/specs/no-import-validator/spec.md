## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random) are already in scope`

## ADDED Requirements

### Requirement: Importing random names Random
The validator SHALL refuse an import of `random`, or of a name from it, with a
sentence that names `Random`.

#### Scenario: import random
- **WHEN** a program contains `import random`
- **THEN** validation fails with `import is forbidden — random is already in scope as Random, as in Random.randint(1, 6)`

#### Scenario: from random import choice
- **WHEN** a program contains `from random import choice`
- **THEN** validation fails with `import is forbidden — random is already in scope as Random, as in Random.randint(1, 6)`
