# Proposal

## Why

ADR 132 left `html.parser` and `html.entities` out, so a POOP program that
fetches a page has no way to read it. The project owner asked for both, second
of the four deliveries chosen from the survey of the modules POOP does not
mirror.

## What Changes

- **`Html.parser.HTMLParser`**, which a program extends and feeds.
- **`Html.entities`**, the four tables of named characters.
- **New ADR 361**, which amends ADR 132.
- **Docs**: `MIGRATION.md` and `doc/stdlib.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities
- `html-type`: `Html.parser` and `Html.entities`.

## Impact

- Code: `poop/types/html_parser.py`, `html_entities.py` and `html_.py`.
- Tests: `tests/test_types/test_html.py`, and a program run in both languages
  in `tests/test_python_parity.py`.

## Out of scope

- `goahead`, `updatepos`, `check_for_whole_start_tag` and the `parse_*`
  methods, which Python's source marks internal.
