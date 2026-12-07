# no-import-validator Specification

## Purpose

Which statements the `no_import` validator refuses and the sentence it answers
with, including the names POOP injects into every program.

## Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Decimal) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Decimal) are already in scope`

### Requirement: Importing math names Math
The validator SHALL refuse an import of `math`, or of a name from it, with a
sentence that names `Math`.

#### Scenario: import math
- **WHEN** a program contains `import math`
- **THEN** validation fails with `import is forbidden — math is already in scope as Math, as in Math.sqrt(2)`

#### Scenario: from math import sqrt
- **WHEN** a program contains `from math import sqrt`
- **THEN** validation fails with `import is forbidden — math is already in scope as Math, as in Math.sqrt(2)`

### Requirement: Importing decimal names Decimal
The validator SHALL refuse an import of `decimal`, or of a name from it, with a
sentence that names `Decimal`.

#### Scenario: import decimal
- **WHEN** a program contains `import decimal`
- **THEN** validation fails with `import is forbidden — decimal is already in scope as Decimal, as in Decimal("1.10")`

#### Scenario: from decimal import Decimal
- **WHEN** a program contains `from decimal import Decimal, getcontext`
- **THEN** validation fails with `import is forbidden — decimal is already in scope as Decimal, as in Decimal("1.10")`
