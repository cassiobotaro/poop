## Why

A POOP program cannot wait, time a piece of work or read the clock as a number: `import time` is refused (ADR 9), and `Date.timetuple()` was left out because POOP had no `struct_time` (ADR 101). The owner asked for `time` as a mirror, with its constants and attributes as attributes and its functions on the module's holder.

## What Changes

- `Time`, already `datetime.time`, also holds the `time` module: every function is a class-side message (`Time.sleep(1)`, `Time.perf_counter()`, `Time.gmtime(0)`) and every constant a class attribute (`Time.timezone`, `Time.CLOCK_MONOTONIC`).
- `Time.struct_time` is a `tuple` type whose fields are read-only attributes; `Time.get_clock_info(name)` answers a `ClockInfo` with attribute fields.
- `strftime` and `tzname` answer the module's on the class and `datetime.time`'s on an instance. `strptime` stays `datetime.time`'s.
- `Date.timetuple()`, `DateTime.timetuple()` and `DateTime.utctimetuple()` answer a `struct_time`.
- `import time` names `Time`.
- Left out: `clock_settime`, `clock_settime_ns`, `tzset`, `pthread_getcpuclockid`.

## Capabilities

### New Capabilities
- `time-module`: `Time`'s class side as the `time` module, `struct_time` and `ClockInfo`.

### Modified Capabilities
- `datetime-types`: `timetuple` and `utctimetuple` are messages.
- `no-import-validator`: `import time` names `Time`.

## Impact

`poop/types/time_.py` (new), `poop/types/datetime_.py`, `poop/validators/no_import.py`, tests, ADR 180 (amends ADR 101), `README.md`, `MIGRATION.md`, `AGENTS.md`. No new injected name.
