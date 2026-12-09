## ADDED Requirements

### Requirement: The Warning tree is mirrored under Exception
`Warning` and its eleven builtin subclasses SHALL be names a program can
write, `Warning` under `Exception` and the rest under `Warning`, as in
CPython's tree.

#### Scenario: Caught by its parent
- **WHEN** a filter set to `error` turns `Warnings.warn("boom", RuntimeWarning)` into an error inside a `Try` with `except_(Warning, lambda e: e.kind().name())`
- **THEN** it answers `RuntimeWarning`
