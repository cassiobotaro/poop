## ADDED Requirements

### Requirement: Importing time names Time
The validator SHALL refuse an import of `time`, or of a name from it, with a
sentence that names `Time`, which carries the module (ADR 180).

#### Scenario: import time
- **WHEN** a program contains `import time`
- **THEN** validation fails with `import is forbidden — time is already in scope as Time, as in Time.sleep(1)`

#### Scenario: from time import sleep
- **WHEN** a program contains `from time import sleep, perf_counter`
- **THEN** validation fails with `import is forbidden — time is already in scope as Time, as in Time.sleep(1)`
