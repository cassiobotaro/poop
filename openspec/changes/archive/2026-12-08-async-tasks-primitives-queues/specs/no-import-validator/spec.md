## ADDED Requirements

### Requirement: Importing asyncio names Async
The validator SHALL refuse an import of `asyncio`, or of a name from it,
with a sentence that names `Async`.

#### Scenario: import asyncio
- **WHEN** a program contains `import asyncio`
- **THEN** validation fails with `import is forbidden — asyncio is already in scope as Async, as in Async.run(obj.main())`

#### Scenario: from asyncio import Queue
- **WHEN** a program contains `from asyncio import Queue`
- **THEN** validation fails with `import is forbidden — asyncio is already in scope as Async, as in Async.run(obj.main())`
