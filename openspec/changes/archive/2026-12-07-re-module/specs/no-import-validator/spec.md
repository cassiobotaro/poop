## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Re) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Re) are already in scope`

## ADDED Requirements

### Requirement: Importing re names Re
The validator SHALL refuse an import of `re`, or of a name from it, with a
sentence that names `Re`.

#### Scenario: import re
- **WHEN** a program contains `import re`
- **THEN** validation fails with `import is forbidden — re is already in scope as Re, as in Re.search("a+", "baa")`

#### Scenario: from re import sub
- **WHEN** a program contains `from re import sub`
- **THEN** validation fails with `import is forbidden — re is already in scope as Re, as in Re.search("a+", "baa")`
