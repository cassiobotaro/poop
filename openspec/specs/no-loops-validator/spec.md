# no-loops-validator Specification

## Purpose
`no_loops`, which refuses Python's loop statements; this delta records only
the wording of its `async for` row.

## Requirements

### Requirement: async for names its message substitutes
The validator SHALL refuse `async for` with a sentence that names `do` on an
async generator and `Async.for_each`, its substitutes (ADR 350).

#### Scenario: An async for loop
- **WHEN** an async method contains `async for x in xs: pass`
- **THEN** validation fails with `async for loops are forbidden — use stream.do(lambda x: …).await_() or Async.for_each(stream, lambda x: …).await_()`
