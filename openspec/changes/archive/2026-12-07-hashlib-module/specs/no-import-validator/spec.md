## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Base64, Hashlib) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Base64, Hashlib) are already in scope`

## ADDED Requirements

### Requirement: Importing hashlib names Hashlib
The validator SHALL refuse an import of `hashlib`, or of a name from it, with
a sentence that names `Hashlib`.

#### Scenario: import hashlib
- **WHEN** a program contains `import hashlib`
- **THEN** validation fails with `import is forbidden — hashlib is already in scope as Hashlib, as in Hashlib.sha256(b"poop")`
