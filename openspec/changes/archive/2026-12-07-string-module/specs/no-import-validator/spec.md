## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, String) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, String) are already in scope`

## ADDED Requirements

### Requirement: Importing string names String
The validator SHALL refuse an import of `string`, or of a name from it, with a
sentence that names `String`.

#### Scenario: import string
- **WHEN** a program contains `import string`
- **THEN** validation fails with `import is forbidden — string is already in scope as String, as in String.capwords("hello world")`

#### Scenario: from string import Template
- **WHEN** a program contains `from string import Template`
- **THEN** validation fails with `import is forbidden — string is already in scope as String, as in String.capwords("hello world")`
