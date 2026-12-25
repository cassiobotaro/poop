# 117. Calendar is an injected class mirroring the calendar module

Date: 2026-12-08

## Status

Accepted

Amended by [317. What a mirror's object sends itself reaches the override](0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md)

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. A POOP program that asks whether a year is leap, which weekday a date falls on, or that prints a month as a grid writes the arithmetic by hand, and `import calendar` is refused (ADR 9).

The project owner asked for `calendar` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `int` has no `isleap`, so the functions cannot be messages of a year. The owner also ruled that what is an attribute in Python is an attribute in POOP (ADR 114), so a calendar's `firstweekday` is read and assigned as an attribute, not sent as a message.

`calendar` is more than functions. It holds name sequences, two `IntEnum`s with their members exported as module constants, two exceptions, and the `Calendar`, `TextCalendar` and `HTMLCalendar` classes. Two more classes, `LocaleTextCalendar` and `LocaleHTMLCalendar`, set the process's locale while they format, and three methods of `Calendar` answer `datetime.date`s, a type POOP does not have.

## Decision

`Calendar` is injected into every program beside the other injected classes. It has no instances: `Calendar()` is refused, and the refusal names `Calendar.TextCalendar()` for the program that wanted a calendar object.

Every function in Python 3.15's `calendar.__all__` is a message of the class, under that name and with `calendar`'s parameters. `weekday` answers a member of `Calendar.Day`, and `monthrange` answers one as its first element, as Python's do. `prmonth` and `prcal` print, as Python's do. `setfirstweekday` changes `calendar`'s module-wide setting, as in Python, so it lasts for the rest of the run.

The rest of `__all__` is attributes of the class:

- `day_name`, `day_abbr`, `month_name`, `month_abbr`, `standalone_month_name` and `standalone_month_abbr` are `tuple`s of `str`, read once. Python's are sequences that read the current locale on each access; a POOP program never changes the locale, so a `tuple` answers the same.
- `Day` and `Month` are POOP `IntEnum`s (ADR 103), and `MONDAY` to `SUNDAY` and `JANUARY` to `DECEMBER` are their members, so `Calendar.SUNDAY + 1` is `7`. A member prints its class's name, `Day.TUESDAY`, where Python prints `calendar.TUESDAY`.
- `IllegalMonthError` is a `ValueError` and an `IndexError`, and `IllegalWeekdayError` a `ValueError`, as in Python, so `except_(ValueError, …)` catches both.
- `Calendar.Calendar`, `Calendar.TextCalendar` and `Calendar.HTMLCalendar` make calendar objects, as `Textwrap.TextWrapper` makes a wrapper (ADR 104). Each answers every public method of Python's class under its name and parameters. `firstweekday` is an attribute a program reads and assigns, and so are `HTMLCalendar`'s seven CSS settings, as in Python. A list setting answers a fresh `list`, so a program changes it by assigning a whole list. `formatyearpage` and `formatmonthpage` answer `bytes`, as Python's do. The `iter…` methods answer one-shot iterators named after the message, as `Heapq.merge` does, and check the month when the message is sent.

Left out:

- `LocaleTextCalendar` and `LocaleHTMLCalendar`. They switch the process's locale while they format, and what they answer depends on the locales installed on the machine running the program.
- `itermonthdates`, `monthdatescalendar` and `yeardatescalendar`. They answer `datetime.date`s, and POOP has no date type yet. Adding them once one exists is a later decision.
- Names outside `__all__`, such as `main`, `error` and `EPOCH`.

Refusals follow ADR 38 and ADR 94: a wrong kind in POOP's words (`#isleap's year must be an int, got a str`), a wrong value in `calendar`'s own sentence raised as the mirror (`IllegalMonthError: bad month number 13; must be 1-12`).

## Consequences

- `import calendar` is answered with `import is forbidden — calendar is already in scope as Calendar, as in Calendar.isleap(2028)`. The general sentence lists `Calendar` among the injected names.
- A program's own class named `Calendar` is refused as a shadow of an injected name.
- `calendar.Calendar` is reached as `Calendar.Calendar`, so the base class and the module share a name in POOP as they do in Python.
- `tests/test_types/test_calendar.py` holds `Calendar` to `calendar.__all__` and each calendar class to its Python class, less what this ADR leaves out: a name a later Python adds fails it until `Calendar` answers it.
