# Proposal

## Why

A POOP program that asks whether a year is leap, which weekday a date falls
on, or that prints a month as a grid writes the arithmetic by hand, and
`import calendar` is refused (ADR 9).

The project owner asked for Python's `calendar` module under the rules set for
`Math` (ADR 94): the module is an injected class, its constants are
attributes, and a message lives on a POOP type only when Python has a builtin
or a method of that type behind it. The owner's later rule applies too: what
is an attribute in Python is an attribute in POOP (ADR 115, in its own
change), so `firstweekday` and `HTMLCalendar`'s CSS classes are attributes.

## What Changes

- **`Calendar` is injected into every program**, beside the other injected
  classes, and has no instances.
- **Every function in Python 3.15's `calendar.__all__` is a message of
  `Calendar`**, under its own name and with its own parameters:
  `setfirstweekday`, `firstweekday`, `isleap`, `leapdays`, `weekday`,
  `monthrange`, `monthcalendar`, `prmonth`, `month`, `prcal`, `calendar`,
  `timegm` and `weekheader`.
- **Its constants are attributes**: `day_name`, `day_abbr`, `month_name`,
  `month_abbr`, `standalone_month_name` and `standalone_month_abbr` are
  `tuple`s of `str`; `Day` and `Month` are POOP `IntEnum`s, and `MONDAY` to
  `SUNDAY` and `JANUARY` to `DECEMBER` are their members.
- **Its exceptions are attributes**: `Calendar.IllegalMonthError` (a
  `ValueError` and an `IndexError`) and `Calendar.IllegalWeekdayError` (a
  `ValueError`).
- **Its classes are attributes**: `Calendar.Calendar`, `Calendar.TextCalendar`
  and `Calendar.HTMLCalendar` make calendar objects that answer Python's
  methods; `firstweekday` and the CSS classes are attributes a program reads
  and assigns, as in Python.
- **A wrong kind is refused in POOP's words**; a wrong value raises
  `calendar`'s own exception and sentence.
- **`import calendar` is told where calendar is**: `import is forbidden —
  calendar is already in scope as Calendar, as in Calendar.isleap(2028)`.
  Every other import's sentence lists `Calendar`.
- **New ADR 121.**
- **Docs**: `README.md` (a *Calendar* section), `MIGRATION.md` (the import
  row, a `calendar` section and a `Calendar` reference), `AGENTS.md` (the
  injected names).

## Capabilities

### New Capabilities
- `calendar-type`: the injected `Calendar` class, its functions, constants,
  exceptions and calendar classes.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Calendar`, and `import calendar`
  names `Calendar`.

## Impact

- Code: `poop/types/calendar_.py`, `poop/transformers/calendar_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_calendar.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`, `tests/test_iterator_protocol.py`,
  `tests/test_cloak.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0121-*.md`.

## Out of scope

- **`LocaleTextCalendar` and `LocaleHTMLCalendar`.** They switch the
  process's locale while they format, and what they answer depends on the
  locales installed on the machine.
- **`itermonthdates`, `monthdatescalendar` and `yeardatescalendar`.** They
  answer `datetime.date`s, and POOP has no date type on `main` yet; they can
  follow once one lands.
- **`calendar.main`, `error`, `EPOCH` and the other names outside
  `__all__`.**
- **Messages on `int`.** `2028.isleap()` has no Python method behind it.
