## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics) are already in scope`

## ADDED Requirements

### Requirement: Importing statistics names Statistics
The validator SHALL refuse an import of `statistics`, or of a name from it,
with a sentence that names `Statistics`.

#### Scenario: import statistics
- **WHEN** a program contains `import statistics`
- **THEN** validation fails with `import is forbidden — statistics is already in scope as Statistics, as in Statistics.mean([1, 2, 3])`

#### Scenario: from statistics import mean
- **WHEN** a program contains `from statistics import mean`
- **THEN** validation fails with `import is forbidden — statistics is already in scope as Statistics, as in Statistics.mean([1, 2, 3])`
