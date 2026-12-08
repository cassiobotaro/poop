# Design

The decision, its alternatives and its consequences are ADR 121
(`doc/adr/0121-calendar-is-an-injected-class-mirroring-the-calendar-module.md`).
This file keeps what is specific to the change.

## 1. `Calendar` is built like `Textwrap`

`poop/types/calendar_.py` holds a `@final` class `Calendar(Object,
name="Calendar")` with `__slots__ = ()`, a `__new__` that refuses, its
functions as `@staticmethod`s and its constants, enums, exceptions and classes
as class attributes. `poop/transformers/calendar_.py` holds `NAMESPACE =
{"Calendar": Calendar}`, added to `_BINDING_SOURCES`.

## 2. The calendar classes

`BaseCalendar` (cloaked as `Calendar`), `TextCalendar` and `HTMLCalendar` each
wrap a native `calendar.Calendar`, `TextCalendar` or `HTMLCalendar` in
`_native`, and answer every public method of it but the three that answer
`datetime.date`s. `firstweekday` is a property with a setter, as Python's is.
`HTMLCalendar`'s seven CSS settings are properties with setters over the
native instance's attributes; a list setting answers a fresh `list`, so a
program changes one by assigning, as `calendar`'s documentation does.

`formatyearpage` and `formatmonthpage` answer `bytes`, as Python's do.
`itermonthdays` and its siblings, and `iterweekdays`, answer one-shot
iterators named after the message, as `Heapq.merge` does; the month is
checked when the message is sent.

## 3. `Day` and `Month`

They are POOP `IntEnum`s declared in `calendar_.py` with `Int` values, so a
member answers `int`'s messages and `Calendar.Day(2)` finds `WEDNESDAY`.
`weekday` and `monthrange` turn `calendar`'s own `Day` member into POOP's.

## 4. Exceptions and arguments

`IllegalMonthError` and `IllegalWeekdayError` are built with `PoopExcMeta`
under the mirrors of their Python bases and registered in `NATIVE_TO_POOP`, as
`Statistics.StatisticsError` is. Every integer argument goes through `an_int`;
a week goes through a guard that takes a `list` or `tuple` of `(day, weekday)`
pairs; `timegm` takes a `list` or `tuple` of ints. `calendar`'s value
refusals pass through in its own sentence, raised as the mirror.

## 5. Module-wide state

`setfirstweekday` changes `calendar`'s own module-wide setting, as in Python,
so it lasts for the rest of the run.

## 6. `import calendar`

`no_import`'s table of mirrored modules gains `calendar`, with its sentence.
