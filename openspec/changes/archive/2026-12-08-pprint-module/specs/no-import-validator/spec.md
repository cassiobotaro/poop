## ADDED Requirements

### Requirement: Importing pprint names Pprint
The validator SHALL refuse an import of `pprint` or of a name from it with a
sentence that names `Pprint`, and the sentence for any other import SHALL
list `Pprint` among the injected names.

#### Scenario: import pprint
- **WHEN** a program contains `import pprint`
- **THEN** validation fails with `import is forbidden — pprint is already in scope as Pprint, as in Pprint.pprint(data, width=40)`

#### Scenario: from pprint import pformat
- **WHEN** a program contains `from pprint import pformat`
- **THEN** validation fails with `import is forbidden — pprint is already in scope as Pprint, as in Pprint.pprint(data, width=40)`

#### Scenario: Another import
- **WHEN** a program contains `import os`
- **THEN** the sentence it fails with lists `Pprint` among the injected names
