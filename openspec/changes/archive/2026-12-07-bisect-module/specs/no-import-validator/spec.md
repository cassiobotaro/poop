## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Bisect) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Bisect) are already in scope`

## ADDED Requirements

### Requirement: Importing bisect names Bisect
The validator SHALL refuse an import of `bisect`, or of a name from it, with a
sentence that names `Bisect`.

#### Scenario: import bisect
- **WHEN** a program contains `import bisect`
- **THEN** validation fails with `import is forbidden — bisect is already in scope as Bisect, as in Bisect.bisect([1, 3, 5], 4)`

#### Scenario: from bisect import insort
- **WHEN** a program contains `from bisect import insort`
- **THEN** validation fails with `import is forbidden — bisect is already in scope as Bisect, as in Bisect.bisect([1, 3, 5], 4)`
