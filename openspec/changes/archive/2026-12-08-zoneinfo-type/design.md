# Design

The decision, its alternatives and its consequences are ADR 147. This file
keeps what is specific to the change.

## 1. A shared zone base

`TimeZone`'s `tzinfo` messages (`utcoffset`, `dst`, `tzname`, `fromutc`), its
missing order and its missing arithmetic move to a private mixin, `_Zone`, in
`poop/types/datetime_.py`. `TimeZone` and `ZoneInfo` both build on it, and
`_zone()`, which reads every `tzinfo` argument, accepts any `_Zone`.

## 2. A module of its own

`ZoneInfo` lives in `poop/types/zoneinfo_.py`, which imports `datetime_`.
`to_poop_temporal` imports it lazily when it meets a native `ZoneInfo`, so a
`DateTime`'s `tzinfo` answers the right wrapper without an import cycle.

## 3. TZPATH

`ZoneInfo.TZPATH` is set on the class with `type.__setattr__` at import and
again after every `reset_tzpath`, as Python rebinds `zoneinfo.TZPATH`.

## 4. repr

`_poop_repr` drops `zoneinfo.` and spells a file-read zone's reader as POOP's
`File` repr.
