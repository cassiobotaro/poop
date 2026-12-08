# Proposal

## Why

ADR 101 mirrored `datetime` and left `zoneinfo` out, so a zone is one fixed
offset and a program cannot follow daylight saving time. The project owner
asked for `zoneinfo`.

## What Changes

- **`ZoneInfo` is injected into every program**: Python's `zoneinfo.ZoneInfo`,
  a `tzinfo` from the tz database. `ZoneInfo(key)`, `ZoneInfo.no_cache(key)`
  and `ZoneInfo.from_file(file_obj, key=None)` build one; `from_file` takes a
  binary `File` from `Path.open("rb")`.
- **It is a `tzinfo` wherever `TimeZone` is**: `DateTime(…, tzinfo=z)`,
  `DateTime.now(z)`, `astimezone(z)`, `replace(tzinfo=z)`, and `dt.tzinfo`
  answers it.
- **`key` is a read-only attribute**; `utcoffset`, `dst`, `tzname`,
  `fromutc` and `clear_cache` are messages (ADR 115).
- **The module is class-side**, as `Decimal` holds `decimal`:
  `ZoneInfo.available_timezones()`, `ZoneInfo.reset_tzpath(to)`,
  `ZoneInfo.TZPATH`, `ZoneInfo.ZoneInfoNotFoundError` (a `KeyError`).
- **Left out**: `InvalidTZPathWarning`; POOP has no warnings.
- **`import zoneinfo` names `ZoneInfo`.**
- **New ADR 147**, amending ADR 101.

## Capabilities

### New Capabilities
- `zoneinfo-type`: the injected type, its constructors, messages, module names
  and refusals.

### Modified Capabilities
- `datetime-types`: a `ZoneInfo` is a `tzinfo`.
- `no-import-validator`: the sentence lists `ZoneInfo`, and `import zoneinfo`
  names it.

## Impact

- Code: `poop/types/zoneinfo_.py` (new), `poop/types/datetime_.py` (the
  shared `_Zone` base), `poop/transformers/zoneinfo_.py`,
  `poop/transformers/_registry.py`, `poop/types/_bridge.py`,
  `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_zoneinfo.py` (new), and the namespace,
  no-import, wording-sweep and attribute tests.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0147-*.md`.
