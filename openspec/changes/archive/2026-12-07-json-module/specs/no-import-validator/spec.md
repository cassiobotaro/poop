## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json) are already in scope`

## ADDED Requirements

### Requirement: Importing json names Json
The validator SHALL refuse an import of `json`, or of a name from it, with a
sentence that names `Json`.

#### Scenario: import json
- **WHEN** a program contains `import json`
- **THEN** validation fails with `import is forbidden — json is already in scope as Json, as in Json.dumps([1, 2])`

#### Scenario: from json import loads
- **WHEN** a program contains `from json import loads`
- **THEN** validation fails with `import is forbidden — json is already in scope as Json, as in Json.dumps([1, 2])`
