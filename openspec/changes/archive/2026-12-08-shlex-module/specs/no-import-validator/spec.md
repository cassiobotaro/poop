## ADDED Requirements

### Requirement: Importing shlex names Shlex
The validator SHALL refuse an import of `shlex` or of a name from it with a
sentence that names `Shlex`, and the sentence for any other import SHALL list
`Shlex` among the injected names.

#### Scenario: import shlex
- **WHEN** a program contains `import shlex`
- **THEN** validation fails with `import is forbidden — shlex is already in scope as Shlex, as in Shlex.split("cp 'my file' dest")`

#### Scenario: from shlex import split
- **WHEN** a program contains `from shlex import split`
- **THEN** validation fails with `import is forbidden — shlex is already in scope as Shlex, as in Shlex.split("cp 'my file' dest")`

#### Scenario: Another import
- **WHEN** a program contains `import os`
- **THEN** the sentence it fails with lists `Shlex` among the injected names
