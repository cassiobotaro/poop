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
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, String) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, String) are already in scope`

### Requirement: Importing math names Math
The validator SHALL refuse an import of `math`, or of a name from it, with a
sentence that names `Math`.

#### Scenario: import math
- **WHEN** a program contains `import math`
- **THEN** validation fails with `import is forbidden — math is already in scope as Math, as in Math.sqrt(2)`

#### Scenario: from math import sqrt
- **WHEN** a program contains `from math import sqrt`
- **THEN** validation fails with `import is forbidden — math is already in scope as Math, as in Math.sqrt(2)`

### Requirement: Importing random names Random
The validator SHALL refuse an import of `random`, or of a name from it, with a
sentence that names `Random`.

#### Scenario: import random
- **WHEN** a program contains `import random`
- **THEN** validation fails with `import is forbidden — random is already in scope as Random, as in Random.randint(1, 6)`

#### Scenario: from random import choice
- **WHEN** a program contains `from random import choice`
- **THEN** validation fails with `import is forbidden — random is already in scope as Random, as in Random.randint(1, 6)`

### Requirement: Importing statistics names Statistics
The validator SHALL refuse an import of `statistics`, or of a name from it,
with a sentence that names `Statistics`.

#### Scenario: import statistics
- **WHEN** a program contains `import statistics`
- **THEN** validation fails with `import is forbidden — statistics is already in scope as Statistics, as in Statistics.mean([1, 2, 3])`

#### Scenario: from statistics import mean
- **WHEN** a program contains `from statistics import mean`
- **THEN** validation fails with `import is forbidden — statistics is already in scope as Statistics, as in Statistics.mean([1, 2, 3])`

### Requirement: Importing string names String
The validator SHALL refuse an import of `string`, or of a name from it, with a
sentence that names `String`.

#### Scenario: import string
- **WHEN** a program contains `import string`
- **THEN** validation fails with `import is forbidden — string is already in scope as String, as in String.capwords("hello world")`

#### Scenario: from string import Template
- **WHEN** a program contains `from string import Template`
- **THEN** validation fails with `import is forbidden — string is already in scope as String, as in String.capwords("hello world")`
