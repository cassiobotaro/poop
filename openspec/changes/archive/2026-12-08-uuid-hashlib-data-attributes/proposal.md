# Proposal

## Why

The project owner ruled that whatever is a data attribute or a property in
Python is an attribute in POOP too, not a message. `UUID` and the hash
objects were written as messages (`u.hex()`, `h.digest_size()`) before that
rule, in the same unmerged branch.

## What Changes

- A `UUID`'s sixteen fields are read-only attributes: `u.hex`, `u.int`,
  `u.bytes`, `u.bytes_le`, `u.fields`, `u.urn`, `u.version`, `u.variant`,
  `u.time_low`, `u.time_mid`, `u.time_hi_version`, `u.clock_seq_hi_variant`,
  `u.clock_seq_low`, `u.node`, `u.time`, `u.clock_seq`.
- A hash object's `name`, `digest_size` and `block_size` are read-only
  attributes. `update`, `digest`, `hexdigest` and `copy` stay messages.
- Assigning one is refused with POOP's sentence for a computed attribute.
- ADRs 108 and 109, not yet merged, say so; `README.md` and `MIGRATION.md`
  follow.

## Capabilities

### Modified Capabilities
- `uuid-type`: a `UUID`'s fields are attributes.
- `hashlib-type`: a hash object's data attributes are attributes.

## Impact

- Code: `poop/types/uuid_.py`, `poop/types/hashlib_.py`.
- Tests: `test_uuid.py`, `test_hashlib.py`, `test_cloak.py` (its property
  sweep lists the two classes until the change that drops it lands).
- Docs: `README.md`, `MIGRATION.md`, ADRs 108 and 109.
