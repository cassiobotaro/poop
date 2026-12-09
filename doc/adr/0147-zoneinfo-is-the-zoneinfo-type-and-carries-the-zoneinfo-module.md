# 147. ZoneInfo is the zoneinfo type and carries the zoneinfo module

Date: 2026-12-08

## Status

Accepted

Amends [101. datetime's types are injected under their own names](0101-datetime-types-are-injected-under-their-own-names.md)

Amended by [290. What was left out for want of files, warnings or the machine is mirrored](0290-what-was-left-out-for-want-of-files-warnings-or-the-machine-is-mirrored.md)

## Context

ADR 101 mirrored `datetime` and left `zoneinfo` out, so a `TimeZone`, one fixed offset, is the only zone a program can name. A program that needs daylight saving time cannot express it: `America/Sao_Paulo` was `-02` in the summer of 2018 and `-03` in its winter, and no single `TimeZone` answers both.

Python's `zoneinfo` is one type, `ZoneInfo`, a `tzinfo` built from a key of the IANA tz database, and five module names beside it: `available_timezones()`, `reset_tzpath(to=None)`, the constant `TZPATH`, the exception `ZoneInfoNotFoundError` and the warning `InvalidTZPathWarning`. The database is read from the disk, from the directories in `TZPATH`. ADR 111 gave POOP the disk through `Path`, so reading it is in line with the language.

ADR 97 settled the shape for a module that is mostly one type: one injected name that is the type and also holds what Python keeps beside it in the module (`Decimal.getcontext()`, `Decimal.ROUND_HALF_UP`). ADR 115 settled that a Python attribute is an attribute and a Python method a message. The owner's rule from ADR 94 applies too: a type answers a message only when Python has the method.

## Decision

`ZoneInfo` is injected into every program beside the other injected names. It is the type of its values, built as Python's is: `ZoneInfo("America/Sao_Paulo")`, `ZoneInfo.no_cache(key)`, `ZoneInfo.from_file(file_obj, key=None)`. `ZoneInfo(key)` answers the zone Python already built for that key, so two of them are equal.

A `ZoneInfo` is a `tzinfo` wherever a `TimeZone` is one: `DateTime(…, tzinfo=z)`, `Time(…, tzinfo=z)`, `DateTime.now(z)`, `DateTime.fromtimestamp(ts, z)`, `DateTime.combine(d, t, z)`, `replace(tzinfo=z)` and `astimezone(z)`. `dt.tzinfo` answers the `ZoneInfo` it was given. `TimeZone` and `ZoneInfo` share one private base, `_Zone`, that holds the `tzinfo` protocol: `utcoffset(dt)`, `dst(dt)`, `tzname(dt)` and `fromutc(dt)` answer what Python's do, `none` included.

`key` is a read-only attribute, as in Python, and `none` for a zone read from a file with no key. `clear_cache(*, only_keys=None)` is class-side, as in Python.

The module's names are class-side on `ZoneInfo`: `ZoneInfo.available_timezones()` answers a `set` of `str`, `ZoneInfo.reset_tzpath(to=None)` takes a `list` or `tuple` of `str` or `Path`, and `ZoneInfo.TZPATH` is a `tuple` of `str`, an attribute that `reset_tzpath` rebinds as Python rebinds `zoneinfo.TZPATH`. `ZoneInfo.ZoneInfoNotFoundError` is the mirror of Python's, under `KeyError`'s mirror, as `Path.UnsupportedOperation` is under `NotImplementedError`'s.

`from_file` takes the `File` that `Path(p).open("rb")` answers, the only file object a program holds. A `File` opened in text mode, or any other value, is refused in POOP's words.

`InvalidTZPathWarning` is left out: POOP mirrors no warnings.

`repr` answers Python's with the module name dropped: `ZoneInfo(key='America/Sao_Paulo')`, which builds the zone back, and `DateTime(2026, 1, 15, 12, 0, tzinfo=ZoneInfo(key='America/Sao_Paulo'))`.

Refusals follow ADR 38. A wrong kind is refused in POOP's words (`ZoneInfo's key must be a str, got an int`). A wrong value is `zoneinfo`'s sentence raised as the mirror (`ZoneInfoNotFoundError: No time zone found with key Nope/Zone`, `ValueError: ZoneInfo keys must refer to subdirectories of TZPATH, got: ../etc`). ADR 101's refusal of a wrong `tzinfo` now reads `must be a TimeZone, a ZoneInfo or none`.

## Consequences

- A program can follow daylight saving time: `DateTime.now(ZoneInfo("America/Sao_Paulo"))`.
- ADR 101's consequence that named zones are out of reach no longer holds. A program's own `tzinfo` subclass still is.
- `import zoneinfo` is answered with `import is forbidden — zoneinfo is already in scope as ZoneInfo, as in ZoneInfo("America/Sao_Paulo")`.
- What a key resolves to depends on the machine's tz database, as in Python. A machine without one answers `ZoneInfoNotFoundError` for every key, unless the `tzdata` package is installed.
- `ZoneInfo.reset_tzpath` changes the search path for the whole process, as Python's does.
- POOP injects one more name, which a program cannot rebind.
- A method a later Python adds to `ZoneInfo` fails `tests/test_types/test_zoneinfo.py` until POOP answers it.
