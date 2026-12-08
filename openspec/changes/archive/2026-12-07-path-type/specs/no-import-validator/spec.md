## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Path) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Textwrap, String, Path) are already in scope`

## ADDED Requirements

### Requirement: Importing pathlib names Path
The validator SHALL refuse an import of `pathlib`, or of a name from it, with
a sentence that names `Path`.

#### Scenario: import pathlib
- **WHEN** a program contains `import pathlib`
- **THEN** validation fails with `import is forbidden — pathlib is already in scope as Path, as in Path("data.txt")`

#### Scenario: from pathlib import Path
- **WHEN** a program contains `from pathlib import Path`
- **THEN** validation fails with `import is forbidden — pathlib is already in scope as Path, as in Path("data.txt")`
