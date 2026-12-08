## Context

`Time` is injected as `datetime.time` (ADR 101). `Decimal` (ADR 97) and `ZoneInfo` (ADR 147) already show one name being both a type and the holder of its module. The owner chose that `Time` carries `time` rather than a new name.

## Goals / Non-Goals

**Goals:** every function and constant of `time` reachable from `Time`; `struct_time` as a named tuple with attribute fields; `timetuple` mirrored.

**Non-Goals:** setting a clock or the process's zone; a non-blocking sleep (that is `Async.sleep`).

## Decisions

1. **Functions are staticmethods on `Time`.** `poop/types/time_.py` keeps the functions in a `FUNCTIONS` table, and `Time`'s body adds them as `staticmethod`s, which `PoopMeta` allows on the class side (ADR 37). The module cannot import `_bridge` (circular through `datetime_`), so it builds POOP values directly.
2. **Constants are class attributes**, read once at import: `timezone`, `altzone`, `daylight`, `struct_time` and the platform's `CLOCK_*`.
3. **Shared names answer by receiver.** A `_two_sided` staticmethod gives the module function off the class and the bound method off an instance (`strftime`). A `_two_sided_value` gives the `tzname` pair off the class and the method off an instance. `strptime` stays a class method of `datetime.time`; the class side cannot hold both.
4. **`StructTime` is a `Tuple` subclass** cloaked as `struct_time`, holding the native for its fields, which are properties. It is built from one sequence of 9 to 11 fields; anything else is refused in POOP's words.
5. **Arguments are checked in POOP's words** before the native runs (`#sleep expects a number of seconds`, `#asctime expects a struct_time or a tuple of nine ints`), and `time`'s value sentences pass through as their mirrors.

## Risks / Trade-offs

- `Time.strftime` and `Time(…).strftime` differ → documented in README, MIGRATION and ADR 180, and each matches where Python keeps it.
- `Time.sleep` blocks async tasks → the docs point to `Async.sleep`.
