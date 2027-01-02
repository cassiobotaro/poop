## ADDED Requirements

### Requirement: Importing types names SimpleNamespace
The validator SHALL refuse an import of `types`, or of a name from it, with a
sentence that names `SimpleNamespace`.

#### Scenario: import types
- **WHEN** a program contains `import types`
- **THEN** validation fails with `import is forbidden — types.SimpleNamespace is already in scope as SimpleNamespace, as in SimpleNamespace(x=1)`
