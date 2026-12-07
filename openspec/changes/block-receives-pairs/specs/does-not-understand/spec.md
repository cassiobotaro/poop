# Spec Delta

## MODIFIED Requirements

### Requirement: Smalltalk's enumeration and sequence selectors are mapped
A refusal of `injectInto`, `reject`, `copyFromTo`, `indexOf`, `occurrencesOf`,
`addFirst`, `addLast`, `second`, `allButFirst`, `allButLast`, `doWithIndex`,
`withIndexDo`, `reverseDo`, `withDo`, `withCollect`, `detectMax`, `detectMin`
or `asOrderedCollection` SHALL name the POOP message or spelling that answers
it, when the receiver answers that message.

#### Scenario: A fold
- **WHEN** a program sends `injectInto(0, lambda a, b: a + b)` to `[1, 2]`
- **THEN** an `AttributeError` is raised reading `list does not understand #injectInto — Smalltalk's #injectInto is #reduce here`

#### Scenario: The inverse of a filter
- **WHEN** a program sends `reject(lambda x: x > 1)` to `[1, 2]`
- **THEN** an `AttributeError` is raised reading `list does not understand #reject — Smalltalk's #reject is #filter_false here`

#### Scenario: A selector whose twin is a spelling
- **WHEN** a program sends `addFirst(0)` to `[1, 2]`
- **THEN** an `AttributeError` is raised reading `list does not understand #addFirst — Smalltalk's #addFirst is .insert(0, item) here`

#### Scenario: A loop with the index
- **WHEN** a program sends `doWithIndex(lambda e, i: e)` to `[1, 2]`
- **THEN** an `AttributeError` is raised reading `list does not understand #doWithIndex — Smalltalk's #doWithIndex is .enumerate().do(lambda index, item: …) here`

#### Scenario: Two collections walked together
- **WHEN** a program sends `withDo([3, 4], lambda a, b: a)` to `[1, 2]`
- **THEN** an `AttributeError` is raised reading `list does not understand #withDo — Smalltalk's #withDo is .zip(other).do(lambda a, b: …) here`

