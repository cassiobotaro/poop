## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Textwrap) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Textwrap) are already in scope`

## ADDED Requirements

### Requirement: Importing textwrap names Textwrap
The validator SHALL refuse an import of `textwrap`, or of a name from it,
with a sentence that names `Textwrap`.

#### Scenario: import textwrap
- **WHEN** a program contains `import textwrap`
- **THEN** validation fails with `import is forbidden — textwrap is already in scope as Textwrap, as in Textwrap.fill("some text", width=40)`

#### Scenario: from textwrap import fill
- **WHEN** a program contains `from textwrap import fill`
- **THEN** validation fails with `import is forbidden — textwrap is already in scope as Textwrap, as in Textwrap.fill("some text", width=40)`
