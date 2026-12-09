# Proposal

## Why

The standard library mirrors landed in parallel batches, and a consistency
review found four places where they disagree with one another or with the
decisions made since. The project owner approved all four.

## What Changes

- **A refusal spells a kind one way** (ADR 289): `none`, never `None`;
  `a file opened as text` or `a file opened as bytes`, never `File` or
  `binary mode`; `a list of strs`. About thirty sentences change.
- **What was left out for a reason that no longer holds comes in** (ADR 290):
  `Base64.encode` and `decode`, `Hashlib.file_digest`, `Uuid.uuid1`, `uuid6`,
  `getnode`, `SafeUUID` and `UUID.is_safe`, and
  `ZoneInfo.InvalidTZPathWarning`.
- **A mirrored decorator answers a block** (ADR 291), as `Functools.lru_cache`
  does: `Unittest.skip`, `skipIf`, `skipUnless` and `expectedFailure`,
  `Reprlib.recursive_repr`, and `Warnings.deprecated`.
- **The modules declined on purpose are recorded** (ADR 288): `numbers`,
  `threading` and its neighbours, `inspect` and its neighbours, `wsgiref` and
  `turtle`, with a row in `MIGRATION.md`'s *What has no recipe*.

## Capabilities

### Modified Capabilities
- `base64-type`, `hashlib-type`, `uuid-type`, `zoneinfo-type`: the names
  ADR 290 brings in.
- `unittest-type`, `reprlib-type`, `warnings-type`: the decorators ADR 291
  brings in.
- `collections-type`, `difflib-type`, `exception-mirrors`, `ftplib-type`,
  `timeout-type`, `tomllib-type`, `zoneinfo-type`: sentences reworded by
  ADR 289.

## Impact

- Code: `poop/types/` (the twenty modules whose sentences change, and
  `base64_.py`, `hashlib_.py`, `uuid_.py`, `zoneinfo_.py`, `unittest_.py`,
  `reprlib_.py`, `warnings_.py`).
- Tests: the tests that quote a changed sentence, and new tests for every
  name added; `test_no_python_wording.py` samples `SafeUUID`.
- Docs: `README.md`, `MIGRATION.md`, ADRs 288 to 291, and the Status of the
  ADRs they amend.

## Out of scope

- A specific `no_import` sentence for the declined modules.
- `deprecated` over a class, which Python's form wraps at construction.
