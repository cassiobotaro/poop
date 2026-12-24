# 101. datetime's types are injected under their own names

Date: 2026-12-07

## Status

Accepted

Amended by [131. ZoneInfo is the zoneinfo type and carries the zoneinfo module](0131-zoneinfo-is-the-zoneinfo-type-and-carries-the-zoneinfo-module.md)

Amended by [141. Time carries the time module](0141-time-carries-the-time-module.md)

Amended by [312. A date of a subclass stays of the subclass](0312-a-date-of-a-subclass-stays-of-the-subclass.md)

## Context

A POOP program cannot name a date. `import datetime` is refused (ADR 9), and no POOP type holds a date, a time of day or a duration. ADRs 94 and 95 mirrored `math` and `random` and left every other module to its own decision.

`math` and `random` are functions, so each became a class with no instances whose functions are class-side messages. `datetime` is mostly types: `date`, `time`, `datetime`, `timedelta`, `timezone` and the abstract `tzinfo`. A program holds their values and sends them methods. Its three module constants are already attributes of its types: `MINYEAR` is `date.min.year`, `MAXYEAR` is `date.max.year` and `UTC` is `timezone.utc`.

Three shapes were weighed: one injected name per type in PascalCase (`Date`, `DateTime`), one per type under Python's lowercase names (`date`, `datetime`), and one module mirror holding the types (`Datetime.date(2026, 12, 7)`, `Datetime.UTC`). The `decimal` work had already chosen one name that is both the type and the holder of what Python keeps beside it. Lowercase names would be the first injected names not in PascalCase, and a program's `time` or `date` variable would collide with a type. The module mirror is faithful to `import datetime` but makes every construction two names long.

The owner's rules from ADR 94 apply: a constant is an attribute, and a type answers a message only when its Python twin has a method or a builtin behind it. A field such as `date.year` is a read-only data attribute in Python. The owner has ruled that what is a data attribute in Python is an attribute in POOP too, replacing the last point of ADR 39, which spelled `complex.real` as the message `(1.5).real()`.

## Decision

`Date`, `Time`, `DateTime`, `TimeDelta` and `TimeZone` are injected into every program beside `Try`, `With`, `Async`, `AsyncWith`, `Math` and `Random`. Each is the type of its values, built by calling it with its Python twin's parameters: `Date(2026, 12, 7)`, `TimeDelta(days=1, hours=2)`, `TimeZone(TimeDelta(hours=-3), "BRT")`. `DateTime` is a subclass of `Date`, as `datetime` is of `date`.

Every public method of each Python type is a message of its POOP type under the same name and parameters, answering a POOP value. Python's class methods are class-side messages: `Date.today()`, `DateTime.now(tz)`, `DateTime.combine(d, t)`, `Date.fromisoformat(s)`. A field is a read-only attribute, as in Python: `d.year`, `t.hour`, `td.days`, `dt.tzinfo`. The class constants `min`, `max`, `resolution` and `TimeZone.utc` are attributes. The module constants have no name of their own.

Four methods are left out: `timetuple` and `utctimetuple`, which answer the `time` module's `struct_time`, and `utcnow` and `utcfromtimestamp`, deprecated since Python 3.12. `tzinfo` is not injected, so fixed offsets are the only zones a program can name.

Operators answer what `datetime`'s answer. An operation Python refuses is refused with POOP's binary refusal (`Date does not understand #+ with an int`). `abs` and `divmod` on a `TimeDelta` are messages, as they are on an `int`, and its unary minus is `negated()`.

`str` answers Python's text. `repr` answers Python's with the type names replaced by the injected ones, so `Date(2026, 12, 7).repr()` is `Date(2026, 12, 7)` and `TimeZone.utc.repr()` is `TimeZone.utc`.

Refusals follow ADR 38: a wrong kind in POOP's words (`Date's year must be an int, got a str`), a wrong value in `datetime`'s sentence raised as the mirror (`month must be in 1..12, not 13`). `TimeZone`'s offset bound and `fromutc`'s zone check spell Python calls in CPython's sentence, so POOP words those two.

## Consequences

- `import datetime` is answered with `import is forbidden — datetime's types are already in scope as Date, Time, DateTime, TimeDelta and TimeZone, as in Date.today()`.
- POOP injects five more names. ADR 9's ban on `import` stands, and each further module is its own decision.
- Named zones (`zoneinfo`) and a program's own `tzinfo` are out of reach. A program that needs daylight saving time cannot express it.
- A method a later Python adds to one of the five types fails `tests/test_types/test_datetime.py` until the POOP type answers it.
- `Date`, `Time`, `DateTime`, `TimeDelta` and `TimeZone` cannot be rebound by a program, as `Try` cannot.
