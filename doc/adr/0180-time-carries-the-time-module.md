# 180. Time carries the time module

Date: 2026-12-08

## Status

Accepted

Amends [101. datetime's types are injected under their own names](0101-datetime-types-are-injected-under-their-own-names.md)

## Context

A POOP program cannot wait, time a piece of work or read the clock as a number. `import time` is refused (ADR 9), and ADR 101 left out `timetuple` and `utctimetuple` because they answer the `time` module's `struct_time`, which POOP did not have.

The owner asked for `time` as a mirror, under three rules: a constant, and anything that is an attribute in Python, is an attribute in POOP; a type answers a message only when its Python twin has that method; everything else goes on the module's holder. `struct_time` is a named tuple whose fields are attributes.

`Time` is already injected as `datetime.time`. Two shapes were weighed: a new name for the module, such as `Clock`, and `Time` carrying the module, as `Decimal` carries `decimal` (ADR 97) and `ZoneInfo` carries `zoneinfo` (ADR 147). A new name would be the first mirror whose name is not its module's, and `Time` would still be the name a reader reaches for. The owner chose `Time`.

Three names are both a member of `time` and a method of `datetime.time`: `strftime`, `tzname` and `strptime`. In Python they never meet, since `time.strftime` and `datetime.time.strftime` live on different objects. In POOP they share one class.

## Decision

`Time` holds the `time` module. Every function of the module is a class-side message of `Time` under the same name and parameters: `Time.time()`, `Time.sleep(1)`, `Time.perf_counter()`, `Time.monotonic_ns()`, `Time.localtime()`, `Time.gmtime(0)`, `Time.mktime(t)`, `Time.asctime(t)`, `Time.ctime(secs)`, `Time.get_clock_info("monotonic")`. Where the platform has them, `Time.clock_gettime(id)`, `Time.clock_gettime_ns(id)`, `Time.clock_getres(id)`, `Time.thread_time()` and `Time.thread_time_ns()` are messages too. The module's constants are class attributes: `Time.timezone`, `Time.altzone`, `Time.daylight`, `Time.tzname` and the `CLOCK_*` ids.

`Time.struct_time` is a class attribute holding the type `struct_time`. It is a `tuple` of nine `int`s with every field, `tm_zone` and `tm_gmtoff` included, a read-only attribute, as in Python. Calling it with a list or tuple of nine to eleven fields builds one. Its `n_fields`, `n_sequence_fields` and `n_unnamed_fields` are attributes. `Time.get_clock_info` answers a `ClockInfo` whose `implementation`, `monotonic`, `adjustable` and `resolution` are attributes.

A name shared with `datetime.time` answers by receiver. On the class, `strftime` and `tzname` are the module's: `Time.strftime("%Y", t)` formats a `struct_time` and `Time.tzname` is the attribute pair of zone names. On an instance they are `datetime.time`'s methods: `Time(9, 30).strftime("%H:%M")`, `Time(9, 30).tzname()`. `strptime` stays `datetime.time`'s class method, since the class side cannot hold both and `Time.strptime` already answers a `Time`; `DateTime.strptime(s, f).timetuple()` gives the module's answer.

`Date.timetuple()`, `DateTime.timetuple()` and `DateTime.utctimetuple()` answer a `struct_time`, so ADR 101's list of left-out methods shrinks to `utcnow` and `utcfromtimestamp`.

`Time.sleep` blocks the program, as `time.sleep` blocks Python. Inside an async method it blocks every task, and `Async.sleep(s).await_()` is the one that yields (ADR 140).

Four members are left out. `clock_settime`, `clock_settime_ns` and `tzset` change the process rather than answer the program. `pthread_getcpuclockid` takes a thread id POOP cannot name.

Refusals follow ADR 38. A wrong kind is refused in POOP's words: `Time.sleep("1")` answers `#sleep expects a number of seconds, got a str`, and `Time.asctime([1, 2])` answers `#asctime expects a struct_time or a tuple of nine ints, got a list`. A wrong value raises `time`'s own sentence as its mirror: `Time.sleep(-1)` is `ValueError: sleep length must be non-negative`.

## Consequences

- `import time` is answered with `import is forbidden — time is already in scope as Time, as in Time.sleep(1)`.
- No name is injected: `Time` was already in scope.
- `Time.strftime` and `Time(…).strftime` answer different things. A reader who knows Python finds each where Python keeps it, the module's on the name and the type's on a value.
- A function a later Python adds to `time` fails `tests/test_types/test_time.py` until `Time` answers it or the test lists it as left out.
