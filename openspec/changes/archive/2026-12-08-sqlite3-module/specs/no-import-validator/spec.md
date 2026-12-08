## ADDED Requirements

### Requirement: Importing sqlite3 names Sqlite3
The validator SHALL refuse an import of `sqlite3`, or of a name from it, with
a sentence that names `Sqlite3`.

#### Scenario: import sqlite3
- **WHEN** a program contains `import sqlite3`
- **THEN** validation fails with `import is forbidden — sqlite3 is already in scope as Sqlite3, as in Sqlite3.connect(":memory:")`

#### Scenario: from sqlite3 import connect
- **WHEN** a program contains `from sqlite3 import connect`
- **THEN** validation fails with `import is forbidden — sqlite3 is already in scope as Sqlite3, as in Sqlite3.connect(":memory:")`
