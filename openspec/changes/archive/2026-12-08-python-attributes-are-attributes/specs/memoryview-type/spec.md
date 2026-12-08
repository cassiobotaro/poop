## MODIFIED Requirements

### Requirement: A memoryview says whether its bytes can change with readonly
A `MemoryView` SHALL answer the attribute `readonly` with a `Boolean`: `true`
when the view is over `bytes`, `false` when it is over a `bytearray`, as
CPython's `memoryview.readonly` reports. It is an attribute, as in CPython.

#### Scenario: A view over bytes is read-only
- **WHEN** a program reads `memoryview(b"ab").readonly`
- **THEN** the answer prints `True`

#### Scenario: A view over a bytearray is not
- **WHEN** a program reads `memoryview(bytearray(b"ab")).readonly`
- **THEN** the answer prints `False`

#### Scenario: A slice keeps the answer of the view it came from
- **WHEN** a program reads `memoryview(bytearray(b"abc")).slice(1).readonly`
- **THEN** the answer prints `False`
