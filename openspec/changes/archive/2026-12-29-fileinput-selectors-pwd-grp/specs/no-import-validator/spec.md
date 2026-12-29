## ADDED Requirements

### Requirement: Importing fileinput names Fileinput
The validator SHALL refuse an import of `fileinput`, or of a name from it, with a
sentence that names `Fileinput`.

#### Scenario: import fileinput
- **WHEN** a program contains `import fileinput`
- **THEN** validation fails with `import is forbidden — fileinput is already in scope as Fileinput, as in Fileinput.input("notes.txt")`

### Requirement: Importing selectors names Selectors
The validator SHALL refuse an import of `selectors`, or of a name from it, with a
sentence that names `Selectors`.

#### Scenario: import selectors
- **WHEN** a program contains `import selectors`
- **THEN** validation fails with `import is forbidden — selectors is already in scope as Selectors, as in Selectors.DefaultSelector()`

### Requirement: Importing pwd names Pwd
The validator SHALL refuse an import of `pwd`, or of a name from it, with a
sentence that names `Pwd`.

#### Scenario: import pwd
- **WHEN** a program contains `import pwd`
- **THEN** validation fails with `import is forbidden — pwd is already in scope as Pwd, as in Pwd.getpwnam("root")`

### Requirement: Importing grp names Grp
The validator SHALL refuse an import of `grp`, or of a name from it, with a
sentence that names `Grp`.

#### Scenario: import grp
- **WHEN** a program contains `import grp`
- **THEN** validation fails with `import is forbidden — grp is already in scope as Grp, as in Grp.getgrnam("root")`
