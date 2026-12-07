# Proposal

## Why

A block goes by three names. A lambda answers `function` to `class_name()`,
prints as `<block>`, is refused as `block expects 1 argument, got 2`, and is
refused a message as `function does not understand #foo`:

```text
$ poop -c 'b = lambda: 1
b.class_name().print()
b.print()
b.foo()'
function
<block>
poop: AttributeError: function does not understand #foo — try :methods to list its messages
```

The documentation calls it a block throughout (`README.md`, `MIGRATION.md`,
ADR 28, ADR 41), and so do the refusals that teach (`#map expects a block`,
`an int cannot be called — it is not a block`). `function` is CPython's class
for a lambda, a name a program never writes: `no_free_functions` refuses a
free `def`, and no POOP sentence offers a function.

## What Changes

- `Block` and `_MethodBlock` are cloaked as `block`. `class_name()` answers
  `block`, a refusal reads `block does not understand #foo`, and the class
  reads `<class 'block'>`.
- New ADR 92, amending ADR 14, whose list of non-builtin wrappers says that
  `Block` answers `function`.

## Capabilities

### New Capabilities
<!-- none -->

### Modified Capabilities
- `does-not-understand`: the two scenarios that quote `function does not
  understand` quote `block does not understand`.
- `method-blocks`: a requirement that a method read off an object answers
  `block`.

## Impact

- Code: `poop/types/block.py` (the two `name=` keywords).
- Tests: `tests/test_types/test_block.py`, `tests/test_types/test_meta.py`,
  `tests/test_types/test_object.py`.
- Docs: `doc/adr/0092-*.md` and its *Amends* line, `MIGRATION.md` where it
  names the class.

## Out of scope

- **`<block>` as the printed form.** It stays; it is the name this change
  adopts.
- **`is_instance` against a block's class.** No name for it is reachable from
  a program, as `function` was not.
