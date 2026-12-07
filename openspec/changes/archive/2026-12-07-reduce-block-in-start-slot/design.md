# Design

## Context

`_IterableMixin.reduce(init=MISSING, block=MISSING)` checks `init` first and
then hands `block` to `a_block`, whose sentence for an absent argument is
`#reduce expects a block, got nothing`. A lone block arrives as `init`.

## Goals / Non-Goals

**Goals:** the refusal for a lone block names the start value as what comes
first, and the other two refusals keep their wording.

**Non-Goals:** changing what `reduce` accepts (`proposal.md`, *Out of scope*).

## Decisions

### 1. Read a callable start value with no block as the block

The test is `block is MISSING and callable(init)`. A program that means a
callable start value passes a block after it, so the block slot is filled and
the test does not fire. No ADR: what `reduce` accepts does not change.

## Risks / Trade-offs

None found: the branch runs only where the call already fails.
