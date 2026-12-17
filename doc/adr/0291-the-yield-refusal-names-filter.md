# 291. The yield refusal names filter

Date: 2026-12-17

## Status

Accepted

Amends [278. A yield in a block a loop or branch runs is refused](0278-a-yield-in-a-block-a-loop-or-branch-runs-is-refused.md)

## Context

ADR 278 refuses a `yield` in a block sent to `do` and the other loops and branches, and its sentence shows the fix: `yield from the method itself, as in yield from xs.select(lambda x: …)`. No collection answers `select`; the message that keeps the elements a block accepts is `filter`, as Python's `filter` is. A program that followed the advice was told `list does not understand #select`.

## Decision

- The refusal reads `… yield from the method itself, as in yield from xs.filter(lambda x: …)`.

## Consequences

- The fix the refusal shows runs.
