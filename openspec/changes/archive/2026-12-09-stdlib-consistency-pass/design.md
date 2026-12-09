# Design

## Decorators as blocks

A decorator with arguments answers a `Block` over a function that takes the
target. The target may be a `Block`, a plain function (a `def` named again in
the class body), or, for `skip`, a `TestCase` class.

- `Unittest`: a marked test is `_Marked`, a `Block` subclass holding the skip
  reason and the expected-failure flag. A class body keeps a `Block` as it is,
  and `_native_case` reads the entry and sets the attributes Python's own
  decorators set (`__unittest_skip__`, `__unittest_skip_why__`,
  `__unittest_expecting_failure__`), so CPython's runner reports them. A
  skipped class is recorded in a module dict, since `PoopMeta` keeps a class's
  attributes to its body, and its native case carries the two skip attributes.
- `Reprlib.recursive_repr` hands the target's function to
  `reprlib.recursive_repr` with the fill value as a POOP `Str`, and wraps the
  result in a `Block`.
- `Warnings.deprecated` wraps the target in a `Block` that sends
  `Warnings.warn`, whose frame walk skips POOP's own frames, so `stacklevel=1`
  names the caller.

## Files and machines

`Base64.encode`/`decode` and `Hashlib.file_digest` take a `File` whose
`_binary` is set and work on its native file; `file_digest` builds the hash
with `Hashlib.new` and feeds it, so it answers POOP's hash type. Disk failures
are worded as `Path`'s are.
