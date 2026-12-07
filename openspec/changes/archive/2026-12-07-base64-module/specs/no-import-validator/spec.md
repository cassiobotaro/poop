## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Base64) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Base64) are already in scope`

## ADDED Requirements

### Requirement: Importing base64 names Base64
The validator SHALL refuse an import of `base64`, or of a name from it, with a
sentence that names `Base64`.

#### Scenario: import base64
- **WHEN** a program contains `import base64`
- **THEN** validation fails with `import is forbidden — base64 is already in scope as Base64, as in Base64.b64encode(b"hi")`

#### Scenario: from base64 import b64encode
- **WHEN** a program contains `from base64 import b64encode`
- **THEN** validation fails with `import is forbidden — base64 is already in scope as Base64, as in Base64.b64encode(b"hi")`
