# Proposal

## Why

`items`, `enumerate` and `zip` answer tuples, and a block that names the two
halves of one is refused:

```text
$ poop -c '{"a": 1}.items().do(lambda k, v: k.print())'
poop: TypeError: block expects 2 arguments, got 1
```

Python unpacks in the `for` target (`for k, v in d.items()`), which POOP bans,
and a lambda cannot unpack its parameter. So a program writes `pair.at(0)` and
`pair.at(1)`: `examples/basics/grades.py`, `examples/idiomatic/pipeline.py` and
`examples/idiomatic/roman_numerals.py` do, and `MIGRATION.md` teaches it
(`# pair.at(0) is index, pair.at(1) is value`). Smalltalk answers the same walk
with a two-argument block, `keysAndValuesDo: [:k :v | …]`, and POOP's own hint
for that selector points at `#items`, where the two-argument block fails.

## What Changes

- **A block handed one tuple spreads it when its parameters ask for the
  parts.** When a block is called with one positional argument, that argument
  is a `tuple` of two or more elements, the call fails to bind, and the block
  takes exactly that many positional arguments, the block is called with the
  elements instead. `d.items().do(lambda k, v: …)`, `xs.enumerate().do(lambda
  i, x: …)` and `xs.zip(ys).map(lambda a, b: a + b)` work, and so does every
  other message that hands a block one element (`filter`, `find`, `all`,
  `any`, `sorted(key=…)`, `min`/`max(key=…)`).
- **No call that binds today changes.** The spread is tried only after the call
  with the tuple has failed to bind, so a one-parameter block still receives
  the tuple.
- **The Smalltalk hints name the two-argument block.** `doWithIndex`,
  `withIndexDo`, `keysAndValuesDo`, `withDo` and `withCollect` answer with a
  two-parameter block.
- **New ADR 91.**
- **`MIGRATION.md`**: the `enumerate` / `zip` recipe and the *Blocks* table.

## Capabilities

### New Capabilities
<!-- none -->

### Modified Capabilities
- `block-arity`: a requirement for the spread.
- `does-not-understand`: the `doWithIndex` scenario quotes the new hint.

## Impact

- Code: `poop/types/block.py` (`Block.__call__`), `poop/types/_selectors.py`.
- Tests: `tests/test_types/test_block.py`, `tests/test_types/test_does_not_understand.py`.
- Docs: `MIGRATION.md`, `doc/adr/0091-*.md`.
- Examples: the three programs above use the two-argument block.

## Out of scope

- **A method read off an object** (`xs.do(self.visit)`). A `_MethodBlock`
  rewords its own binding failure with the method's name, and a method is
  called with its parameters by name at the call sites that read it.
- **A call with more than one argument.** `reduce(0, lambda acc, k, v: …)`
  hands the block two; spreading one of them would be a guess.
- **A `list` element.** A tuple is a record whose positions mean something; a
  list is a collection of like items.
