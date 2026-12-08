## ADDED Requirements

### Requirement: Importing graphlib names Graphlib
The validator SHALL refuse an import of `graphlib` or of a name from it with
a sentence that names `Graphlib`, and the sentence for any other import SHALL
list `Graphlib` among the injected names.

#### Scenario: import graphlib
- **WHEN** a program contains `import graphlib`
- **THEN** validation fails with `import is forbidden — graphlib is already in scope as Graphlib, as in Graphlib.TopologicalSorter({"b": ["a"]})`

#### Scenario: from graphlib import TopologicalSorter
- **WHEN** a program contains `from graphlib import TopologicalSorter`
- **THEN** validation fails with `import is forbidden — graphlib is already in scope as Graphlib, as in Graphlib.TopologicalSorter({"b": ["a"]})`

#### Scenario: Another import
- **WHEN** a program contains `import os`
- **THEN** the sentence it fails with lists `Graphlib` among the injected names
