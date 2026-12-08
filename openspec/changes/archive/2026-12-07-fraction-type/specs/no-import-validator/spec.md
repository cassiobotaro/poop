## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Fraction) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Fraction) are already in scope`

## ADDED Requirements

### Requirement: Importing fractions names Fraction
The validator SHALL refuse an import of `fractions`, or of a name from it,
with a sentence that names `Fraction`.

#### Scenario: from fractions import Fraction
- **WHEN** a program contains `from fractions import Fraction`
- **THEN** validation fails with `import is forbidden — fractions is already in scope as Fraction, as in Fraction(3, 4)`
