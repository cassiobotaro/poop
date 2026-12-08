# calendar-type Specification

## Purpose

`Calendar`, the injected class that mirrors Python's `calendar` module: its
functions as class-side messages, its constants, enums and exceptions as
attributes, and the calendar objects its classes make.

## Requirements

### Requirement: Calendar is reachable and has no instances
`Calendar` SHALL be in scope in every program with no import, SHALL answer
`Calendar` to `name()`, and SHALL refuse to be instantiated.

#### Scenario: Its name
- **WHEN** a program runs `Calendar.name().print()`
- **THEN** it prints `Calendar`

#### Scenario: Instantiating it
- **WHEN** a program runs `Calendar()`
- **THEN** a `TypeError` is raised reading `Calendar has no instances — send its functions to the class, as in Calendar.isleap(2028), or make a Calendar.TextCalendar()`

#### Scenario: Shadowing it
- **WHEN** a program contains `Calendar = 1`
- **THEN** validation fails as it does for `Math = 1`

### Requirement: Every calendar function is a message of Calendar
`Calendar` SHALL answer every function in Python 3.15's `calendar.__all__` as
a message under the same name and parameters, answering what `calendar`
answers as a POOP value.

#### Scenario: A leap year
- **WHEN** a program runs `Calendar.isleap(2028).print()`
- **THEN** it prints `True`

#### Scenario: A weekday is a Day
- **WHEN** a program runs `Calendar.weekday(2026, 12, 8).repr().print()`
- **THEN** it prints `Day.TUESDAY`

#### Scenario: A month's range
- **WHEN** a program runs `Calendar.monthrange(2026, 2).repr().print()`
- **THEN** it prints `(Day.SUNDAY, 28)`

#### Scenario: A month as text
- **WHEN** a program runs `Calendar.month(2026, 2).print()`
- **THEN** it prints what Python's `print(calendar.month(2026, 2))` prints

#### Scenario: The module-wide first weekday
- **WHEN** a program runs `Calendar.setfirstweekday(Calendar.SUNDAY)` and `Calendar.weekheader(2).print()`
- **THEN** it prints `Su Mo Tu We Th Fr Sa`

### Requirement: Constants, enums and exceptions are attributes
`Calendar` SHALL hold `calendar`'s name sequences as `tuple`s of `str`, its
`Day` and `Month` enums and their members as POOP `IntEnum`s, and its two
exceptions as attributes.

#### Scenario: A month's name
- **WHEN** a program runs `Calendar.month_name.at(1).print()`
- **THEN** it prints `January`

#### Scenario: A weekday constant is an int
- **WHEN** a program runs `(Calendar.SUNDAY + 1).print()`
- **THEN** it prints `7`

#### Scenario: A bad month
- **WHEN** a program runs `Calendar.monthrange(2026, 13)`
- **THEN** a `Calendar.IllegalMonthError` is raised reading `bad month number 13; must be 1-12`, which `except_(IndexError, …)` and `except_(ValueError, …)` catch

### Requirement: Calendar objects answer Python's methods
`Calendar.Calendar`, `Calendar.TextCalendar` and `Calendar.HTMLCalendar`
SHALL make objects that answer every method of Python's classes but the
three that answer `datetime.date`s, with `firstweekday` and `HTMLCalendar`'s
CSS classes as attributes a program reads and assigns.

#### Scenario: A text month
- **WHEN** a program runs `Calendar.TextCalendar().formatmonth(2026, 2).print()`
- **THEN** it prints what Python's `print(calendar.TextCalendar().formatmonth(2026, 2))` prints

#### Scenario: Assigning the first weekday
- **WHEN** a program runs `c = Calendar.TextCalendar()`, `c.firstweekday = 6` and `c.formatweekheader(2).print()`
- **THEN** it prints `Su Mo Tu We Th Fr Sa`

#### Scenario: Walking a month
- **WHEN** a program runs `list(Calendar.Calendar().itermonthdays2(2026, 2)).at(6).repr().print()`
- **THEN** it prints `(1, 6)`

#### Scenario: An HTML CSS class
- **WHEN** a program runs `h = Calendar.HTMLCalendar()`, `h.cssclass_noday = "empty"` and `h.formatday(0, 0).print()`
- **THEN** it prints `<td class="empty">&nbsp;</td>`

### Requirement: A wrong kind is refused
A wrong kind of argument SHALL be refused as a `TypeError` in POOP's words.

#### Scenario: A str year
- **WHEN** a program runs `Calendar.isleap("2028")`
- **THEN** a `TypeError` is raised reading `#isleap's year must be an int, got a str`
