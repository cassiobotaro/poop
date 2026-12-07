r"""
Log lines

Reads the level, the time and the message out of a few log lines with one
compiled pattern and its named groups, counts the errors, and masks the
digits of every card number before a line is shown.

Smalltalk (Pharo's regex package):
    | pattern |
    pattern := '(\w+) (\d\d:\d\d) (.*)' asRegex.
    lines do: [:line |
        (pattern matches: line) ifTrue: [
            Transcript showCr: (pattern subexpression: 2), ' at ',
                (pattern subexpression: 3)]].
    Transcript showCr: ('card 4111 2222' copyWithRegex: '\d' matchesReplacedWith: '*').
"""


class LogReader:
    def __init__(self, lines):
        self.lines = lines
        self.pattern = Re.compile(
            "(?P<level>[a-z]+) (?P<time>\\d\\d:\\d\\d) (?P<text>.*)", Re.IGNORECASE
        )

    def entries(self):
        return self.lines.map(lambda line: self.pattern.fullmatch(line)).filter(
            lambda found: found.not_none()
        )

    def show(self, entry):
        masked = Re.sub("\\d{4}", lambda m: "****", entry.group("text"))
        (
            entry.group("level").upper() + " at " + entry.group("time") + ": " + masked
        ).print()

    def run(self):
        self.entries().do(lambda entry: self.show(entry))
        errors = Re.findall(
            "^error", "\n".join(self.lines), Re.MULTILINE | Re.IGNORECASE
        )
        ("errors: " + str(errors.len())).print()


LogReader(
    [
        "INFO 09:12 started",
        "error 09:13 card 4111 2222 declined",
        "not a log line",
        "ERROR 09:20 disk full",
    ]
).run()
