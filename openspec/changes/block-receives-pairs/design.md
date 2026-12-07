# Design

## Context

Every lambda is a `Block` (ADR 28). `Block.__call__` calls the wrapped
function and, on a `TypeError` whose traceback stops at its own frame, rewords
the binding failure (ADR 45). That `except` branch is reached only by a call
that already fails, so a check there costs a working call nothing.

## Goals / Non-Goals

**Goals:** a block of N parameters handed one N-tuple receives its elements, on
every message, with no cost to a call that binds.

**Non-Goals:** see `proposal.md`, *Out of scope*.

## Decisions

### 1. The spread lives in `Block.__call__` — ADR 91

ADR 91 records the rule and the alternatives weighed (messages such as
`keys_and_values_do`, or a spread on every call). In `Block.__call__`:

- After a binding failure, `_spread(args, kwargs)` answers the elements when
  `kwargs` is empty, `args` is one `Tuple` of length n ≥ 2, and `_accepted()`
  admits n positional arguments with no keyword-only parameter left required.
- The spread call runs **outside** the `except` block, so an exception the
  block's body raises carries no `__context__` from the binding failure and
  the uncaught report shows no chain link for it (ADR 65).

### 2. The hints quote the new spelling

The rows in `SMALLTALK_SELECTORS` for `doWithIndex`, `withIndexDo`,
`keysAndValuesDo`, `withDo` and `withCollect` become `(spelling, needs)` pairs
with a two-parameter block.

## Risks / Trade-offs

- A block that takes two parameters by mistake and is handed a pair now runs
  where it was refused. That mistake was already one that a refusal named only
  by its count.
