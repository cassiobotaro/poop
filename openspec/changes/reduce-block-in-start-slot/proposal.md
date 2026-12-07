# Proposal

## Why

`reduce` takes a start value and then a block. A program that passes the block
alone, the way `functools.reduce(f, xs)` and Smalltalk's `fold:` read, is told
the opposite of what it wrote:

```text
$ poop -c '[1, 2].reduce(lambda a, b: a + b)'
poop: TypeError: #reduce expects a block, got nothing — write .reduce(lambda a, b: …)
```

The block is there. It landed in the start slot, so the block slot is empty,
and the hint asks for the same code that just failed.

## What Changes

- When the start slot holds a block and the block slot is empty, `reduce`
  answers `#reduce takes a start value first, then the block — write
  .reduce(start, lambda a, b: …)`.
- The two existing refusals stay: `xs.reduce()` names the start value and the
  block, and `xs.reduce(0)` names the missing block.

## Capabilities

### New Capabilities
<!-- none -->

### Modified Capabilities
- `collection-iterable-methods`: one requirement for the block written in the
  start slot.

## Impact

- Code: `poop/types/_iterable_mixin.py` (`reduce`).
- Tests: `tests/test_block_arguments.py`.
- Docs: none. `MIGRATION.md` already lists `reduce(init, block)` with a
  required start value.

## Out of scope

- **A `reduce` without a start value.** It would answer the first element for
  a non-empty collection and need a refusal for an empty one, a second
  signature for one message. The start value stays required, as `MIGRATION.md`
  states; the refusal now says so.
