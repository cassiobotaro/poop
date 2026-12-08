# Proposal

## Why

A POOP program cannot name a date. `import datetime` is refused (ADR 9), and
no POOP type holds a date, a time of day or a duration. ADRs 94 and 95 made
`math` and `random` mirrored modules and left any other module to its own
decision. The project owner asked for `datetime` next.

`datetime` is unlike `math` and `random`: it is five types, each with values a
program holds and methods it sends them. The `decimal` work settled the shape
for a module that is a type: one injected name that is the type and also holds
what Python keeps on it. The project owner chose that shape here, with one
name per type.

## What Changes

- **Five names are injected into every program**: `Date`, `Time`,
  `DateTime`, `TimeDelta` and `TimeZone`, Python's `date`, `time`,
  `datetime`, `timedelta` and `timezone` under PascalCase names. Each is the
  type of its values: `Date(2026, 12, 7)` builds one, as `date(2026, 12, 7)`
  does.
- **Every method of each Python type is a message of the POOP type**, under
  its name and with its parameters: `d.weekday()`, `d.strftime("%d/%m")`,
  `dt.astimezone(TimeZone.utc)`, `td.total_seconds()`. Python's alternate
  constructors are class-side messages: `Date.today()`, `DateTime.now(tz)`,
  `Date.fromisoformat(s)`, `DateTime.combine(d, t)`, `DateTime.strptime(s, f)`.
- **A field is a read-only attribute**, as in Python: `d.year`, `t.hour`,
  `td.days`, `dt.tzinfo`. The owner's rule that a Python data attribute is a
  POOP attribute replaces the last point of ADR 39.
- **A class constant is an attribute**, as `Math.pi` is (ADR 94): `Date.min`,
  `Date.max`, `DateTime.resolution`, `TimeDelta.max`, `TimeZone.utc`. The
  module constants need no name of their own: `MINYEAR` is `Date.min.year`,
  `MAXYEAR` is `Date.max.year`, `UTC` is `TimeZone.utc`.
- **Operators follow Python**: a date plus a duration is a date, a date minus
  a date is a duration, a duration times a number is a duration, and the five
  compare as Python's do. `DateTime` is a `Date`, as in Python.
- **Values read back as POOP spells them**: `Date(2026, 12, 7).repr()` is
  `Date(2026, 12, 7)`, `TimeZone.utc.repr()` is `TimeZone.utc`.
- **Left out**: `tzinfo` (an abstract class a program would subclass),
  `timetuple` and `utctimetuple` (they answer the unmirrored `time` module's
  `struct_time`), and `utcnow` and `utcfromtimestamp` (deprecated since 3.12).
- **Refusals**: a wrong kind of argument in POOP's words (`Date's year must be
  an int, got a str`); a wrong value in `datetime`'s sentence, raised as the
  mirror (`month must be in 1..12, not 13`), except where that sentence spells
  a Python call (`TimeZone`'s offset bounds), which POOP rewords.
- **`import datetime` is told where datetime is**, and every other import's
  sentence lists the five names.
- **New ADR 101.**
- **Docs**: `README.md` (a *Dates and times* section), `MIGRATION.md` (the
  import row and a `datetime` section), `AGENTS.md` (the injected names), and
  a new example.

## Capabilities

### New Capabilities
- `datetime-types`: the five injected types, their constructors, messages,
  constants, operators and refusals.

### Modified Capabilities
- `no-import-validator`: the sentence lists the five names, and `import
  datetime` names them.

## Impact

- Code: `poop/types/datetime_.py` (new), `poop/transformers/datetime_.py` (its
  namespace), `poop/transformers/_registry.py`, `poop/types/_bridge.py`,
  `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_datetime.py` (new),
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Examples: `examples/idiomatic/calendar.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0101-*.md`.

## Out of scope

- **`zoneinfo`**: named zones such as `America/Sao_Paulo`. Only fixed offsets
  (`TimeZone`) are reachable.
- **`tzinfo` subclasses** written by a program.
- **`time`, `calendar` and any other module.**
