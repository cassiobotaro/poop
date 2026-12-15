# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. Declined modules

- [x] 1.1 Write ADR 205 and add its row to `MIGRATION.md`'s *What has no recipe*.

## 2. Refusal spelling

- [x] 2.1 Reword the sentences ADR 206 names in `poop/types/`. Verify: no refusal says `or None`, `File opened`, `binary mode` or `a list of str` but CPython's own.
- [x] 2.2 Update the tests, specs and `MIGRATION.md` quotes. Write ADR 206.

## 3. Names left out for reasons gone

- [x] 3.1 `Base64.encode`/`decode`, `Hashlib.file_digest`, `Uuid.uuid1`/`uuid6`/`getnode`/`SafeUUID`/`is_safe`, `ZoneInfo.InvalidTZPathWarning`, with tests.
- [x] 3.2 Write ADR 207 and update `MIGRATION.md`.

## 4. Decorators

- [x] 4.1 `Unittest.skip`/`skipIf`/`skipUnless`/`expectedFailure`, `Reprlib.recursive_repr`, `Warnings.deprecated`, with tests.
- [x] 4.2 Write ADR 208 and update `README.md` and `MIGRATION.md`.

## 5. Integration

- [x] 5.1 Run the gate.
- [x] 5.2 Run `openspec validate stdlib-consistency-pass --strict`. Verify: exit 0.
