# Proposal

## Why

A block that raises `StopIteration` ends `do` in silence, makes `all` answer
`True` and `any` answer `False`. The usual cause is `it.next()` sent to an
iterator that has run dry:

```python
e = [].iter()
[1, 2, 3].do(lambda x: e.next())  # visits nothing, raises nothing
"after".print()  # prints after
[1, 2].all(lambda x: e.next()).print()  # True
[1, 2].any(lambda x: e.next()).print()  # False
```

A `Try` around the `do` catches nothing either, because nothing is raised.
`find` does raise, with CPython's sentence for a construct POOP bans:
`RuntimeError: generator raised StopIteration`.

All four messages hand the block to a native iterator (`map`, or a generator
expression), which reads the block's `StopIteration` as the end of the
collection. ADR 23 and ADR 30 already reject both outcomes for `Map` and
`Filter`: a view must not answer "a quietly truncated collection", and no
diagnostic names a generator. The four eager messages were never brought under
that rule. `reduce`, `sorted`, `min`, `max` and `while_true` are not affected:
the same block's `StopIteration` leaves them as itself, with the sentence the
iterator gave it.

## What Changes

- **`do`, `all`, `any` and `find` stop reading a block's `StopIteration` as the
  end of the collection.** The exception leaves the message as the
  `StopIteration` it is, so the report reads
  `StopIteration: list_iterator is exhausted — send #next with a default, or ask #has_next`
  and points at the program's line, and
  `Try(...).except_(StopIteration, handler)` catches it. This is what
  `reduce`, `sorted`, `min`, `max` and `while_true` already do, and what a
  `for` body does in CPython.
- **`find` no longer answers `generator raised StopIteration`.**
- **New ADR**, the next number in `doc/adr/` (82): a block's `StopIteration`
  leaves an eager message as itself, and only the lazy views reword it. The
  alternative it weighs is the views' `RuntimeError` for these four messages
  too; `design.md` has the measurements.
- **`MIGRATION.md`** gains one note under *Collection methods* stating the
  rule for both families.

**BREAKING**, in the narrow sense that programs change behaviour: a program
that today runs to the end, having skipped the rest of a `do` or read a wrong
`True` or `False`, now fails with `StopIteration` at the line that sent the
block. Each such program was already wrong, and none of the 46 examples is one
of them.

## Capabilities

### New Capabilities
<!-- none -->

### Modified Capabilities
- `collection-iterable-methods`: adds the requirement that `do`, `all`, `any`
  and `find` let a `StopIteration` raised by their block leave as itself
  instead of reading it as the end of the collection.

## Impact

- Code: `poop/types/_iterable_mixin.py` only, in the four methods. No subclass
  overrides `do`, `all` or `any`, so the fix reaches every collection, every
  iterator and every lazy view at once. `Str`, `Bytes` and `ByteArray`
  override `find` with CPython's substring search, which takes no block and is
  not touched.
- Tests: a new `tests/test_types/test_iterable_mixin.py`; one more failing
  program in `tests/test_no_python_wording.py`, for `find`.
- Docs: `MIGRATION.md`, and a new `doc/adr/0082-*.md`. `README.md` shows none
  of this and is not edited.
- Speed: `do` costs about 35 ns more per element, 8% on a block that does
  nothing (`design.md`, *Measurements*).

## Out of scope

- **`map`, `filter` and `filter_false`.** Their answer to the same block is
  ADR 23's `RuntimeError: a block ran off the end of an iterator — ask
  #has_next before #next`. A lazy view is a generator and cannot let a
  `StopIteration` through, so that decision stands and no accepted ADR is
  edited.
- **`reduce`, `sorted`, `min`, `max` and `while_true`.** They already answer
  what this change makes the other four answer. They are named in the new ADR
  and in the `MIGRATION.md` note, and their code is not edited.
- **Mutation during the walk.** `d.all(lambda k: d.at_put(k + 1, 0))` answers
  CPython's `dictionary changed size during iteration`, and so does `reduce`;
  only `do` rewords it to `dict changed while it was being iterated`. That is
  a leak of ADR 44's kind, in the same methods, but it is a different failure
  with a different fix and belongs to the wording audit, where it is one
  finding among several.
- **The other findings of the same exploration.** The protocol slots ADR 52
  does not adapt, the remaining CPython wording and the stale docs are
  separate changes, so each can be reviewed on its own.
