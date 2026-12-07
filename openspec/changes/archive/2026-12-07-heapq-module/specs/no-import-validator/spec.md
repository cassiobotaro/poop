## MODIFIED Requirements

### Requirement: An import is refused, naming every injected name
The validator SHALL refuse an `import` statement and a `from ... import`
statement with one sentence, and the sentence SHALL list every name POOP
injects into a program.

#### Scenario: A plain import
- **WHEN** a program contains `import os`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Heapq) are already in scope`

#### Scenario: A from-import
- **WHEN** a program contains `from os import getcwd`
- **THEN** validation fails with `import is forbidden — POOP is the language, not the library; the only names it injects (Try, With, Async, AsyncWith, Math, Random, Statistics, Json, Re, Decimal, Heapq) are already in scope`

## ADDED Requirements

### Requirement: Importing heapq names Heapq
The validator SHALL refuse an import of `heapq`, or of a name from it, with a
sentence that names `Heapq`.

#### Scenario: import heapq
- **WHEN** a program contains `import heapq`
- **THEN** validation fails with `import is forbidden — heapq is already in scope as Heapq, as in Heapq.nsmallest(2, [3, 1, 2])`

#### Scenario: from heapq import heappush
- **WHEN** a program contains `from heapq import heappush`
- **THEN** validation fails with `import is forbidden — heapq is already in scope as Heapq, as in Heapq.nsmallest(2, [3, 1, 2])`
