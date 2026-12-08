"""
Calendar

Plans a sprint: its end date, the working days left after a holiday, and
the kickoff call in two time zones, all through `Date`, `DateTime`,
`TimeDelta` and `TimeZone`. Every date is fixed, so every run prints the
same lines.

Smalltalk:
    | start end holiday kickoff |
    start := Date newDay: 7 month: 12 year: 2026.
    end := start addDays: 13.
    Transcript showCr: end printString.
    Transcript showCr: (end subtractDate: start) printString.

    holiday := Date newDay: 18 month: 12 year: 2026.
    Transcript showCr: ((start to: end) dates
        reject: [:d | d dayOfWeek = 1 or: [d dayOfWeek = 7 or: [d = holiday]]])
        size printString.

    kickoff := DateAndTime year: 2026 month: 12 day: 7
        hour: 9 minute: 30 second: 0 offset: (Duration hours: -3).
    Transcript showCr: kickoff asUTC printString.
"""


class Sprint:
    def __init__(self, start, days):
        self.start = start
        self.end = start + TimeDelta(days=days - 1)

    def dates(self):
        span = (self.end - self.start).days + 1
        return list(range(span)).map(lambda n: self.start + TimeDelta(days=n))

    def working_days(self, holidays):
        return self.dates().filter(
            lambda d: (d.weekday() < 5).and_(lambda: holidays.includes(d).not_())
        )

    def report(self):
        ("Sprint: " + self.start.isoformat() + " to " + self.end.isoformat()).print()
        ("Ends on a " + self.end.strftime("%A")).print()
        holidays = [Date(2026, 12, 18)]
        ("Working days: " + str(list(self.working_days(holidays)).len())).print()

        brasilia = TimeZone(TimeDelta(hours=-3), "BRT")
        kickoff = DateTime(2026, 12, 7, 9, 30, tzinfo=brasilia)
        ("Kickoff: " + kickoff.strftime("%H:%M %Z")).print()
        ("Kickoff: " + kickoff.astimezone(TimeZone.utc).strftime("%H:%M %Z")).print()


Sprint(Date(2026, 12, 7), 14).report()
