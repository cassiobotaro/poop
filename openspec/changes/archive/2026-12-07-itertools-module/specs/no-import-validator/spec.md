## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Itertools) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Fraction, Itertools) are already in scope`

## ADDED Requirements

### Requirement: Importing itertools names Itertools
The validator SHALL refuse an import of `itertools`, or of a name from it,
with a sentence that names `Itertools`.

#### Scenario: import itertools
- **WHEN** a program contains `import itertools`
- **THEN** validation fails with `import is forbidden — itertools is already in scope as Itertools, as in Itertools.count(1)`

#### Scenario: from itertools import chain
- **WHEN** a program contains `from itertools import chain`
- **THEN** validation fails with `import is forbidden — itertools is already in scope as Itertools, as in Itertools.count(1)`
