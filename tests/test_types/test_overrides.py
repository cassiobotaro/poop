"""An object of a mirror's subclass sends itself what the program overrides.

Each program is written both ways, run in Python and in POOP, and prints the
same text (`doc/adr/0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md`).
"""

from typing import TYPE_CHECKING

import pytest

from poop.interpreter import Interpreter

if TYPE_CHECKING:
    from pathlib import Path

_PAIRS = {
    "calendar": (
        """
import calendar
class Boxed(calendar.TextCalendar):
    def formatday(self, day, weekday, width):
        return "[" + super().formatday(day, weekday, width).strip() + "]"
    def formatweekday(self, day, width):
        return "D" + str(day)
    def formatmonthname(self, year, month, width, withyear=True):
        return "month " + str(int(month)) + " " + str(withyear)
    def iterweekdays(self):
        return iter([6, 0, 1])
print(repr(Boxed().formatmonth(2024, 2)))
print(repr(Boxed().formatweek([(1, 0), (2, 1)], 3)), Boxed().formatweekheader(2))
Boxed().prmonth(2024, 2)
print(repr(Boxed(6).formatyear(2024, m=2))[:200])
class Page(calendar.HTMLCalendar):
    cssclasses = ["day"] * 7
    cssclass_month = "m"
    def formatday(self, day, weekday):
        return super().formatday(day, weekday).replace("td", "x")
    def formatweek(self, theweek):
        return "week of " + str(len(theweek)) + super().formatweek(theweek)
print(Page().formatmonth(2024, 2))
class Short(calendar.Calendar):
    def itermonthdays(self, year, month):
        return iter(range(1, 15))
print(repr(Short().monthdayscalendar(2024, 2)), Short().yeardayscalendar(2024, 6)[0][0])
""",
        """
class Boxed(Calendar.TextCalendar):
    def formatday(self, day, weekday, width):
        return "[" + super().formatday(day, weekday, width).strip() + "]"
    def formatweekday(self, day, width):
        return "D" + str(day)
    def formatmonthname(self, year, month, width, withyear=True):
        return "month " + str(month) + " " + str(withyear)
    def iterweekdays(self):
        return [6, 0, 1].iter()
Boxed().formatmonth(2024, 2).repr().print()
(Boxed().formatweek([(1, 0), (2, 1)], 3).repr(), Boxed().formatweekheader(2)).print()
Boxed().prmonth(2024, 2)
Boxed(6).formatyear(2024, m=2).repr().slice(None, 200).print()
class Page(Calendar.HTMLCalendar):
    cssclasses = ["day"] * 7
    cssclass_month = "m"
    def formatday(self, day, weekday):
        return super().formatday(day, weekday).replace("td", "x")
    def formatweek(self, theweek):
        return "week of " + str(theweek.len()) + super().formatweek(theweek)
Page().formatmonth(2024, 2).print()
class Short(Calendar.Calendar):
    def itermonthdays(self, year, month):
        return range(1, 15).iter()
(Short().monthdayscalendar(2024, 2).repr(), Short().yeardayscalendar(2024, 6).at(0).at(0).repr()).print()
""",
    ),
    "logging": (
        """
import io
import logging
class Style(logging.Formatter):
    def formatMessage(self, record):
        return "<" + super().formatMessage(record) + ">"
    def formatException(self, ei):
        return "failed: " + str(ei[1])
    def formatStack(self, stack_info):
        return "stack"
    def usesTime(self):
        print("time?")
        return super().usesTime()
class Loud(logging.StreamHandler):
    def handle(self, record):
        print("handle", record.msg)
        return super().handle(record)
    def filter(self, record):
        print("filter")
        return super().filter(record)
    def format(self, record):
        return super().format(record).upper()
    def flush(self):
        print("flush")
        super().flush()
    def handleError(self, record):
        print("error", record.msg)
    def close(self):
        print("close")
        super().close()
class Swap(logging.Filter):
    def filter(self, record):
        return logging.makeLogRecord({"msg": "swapped " + record.getMessage()})
class App(logging.Logger):
    def handle(self, record):
        print("logger", record.levelname)
        super().handle(record)
    def filter(self, record):
        return record.msg != "drop"
    def isEnabledFor(self, level):
        return level != logging.CRITICAL
    def getEffectiveLevel(self):
        return logging.DEBUG
out = io.StringIO()
app = App("app")
loud = Loud(out)
loud.setFormatter(Style("%(message)s"))
app.addHandler(loud)
app.warning("one")
app.warning("drop")
app.critical("no")
app.debug("deep")
app.warning("%s %s", "a")
app.warning("two", stack_info=True)
try:
    raise ValueError("bad")
except ValueError:
    app.exception("three")
loud.addFilter(Swap())
app.warning("four")
loud.close()
print(repr(out.getvalue()))
""",
        """
class Style(Logging.Formatter):
    def formatMessage(self, record):
        return "<" + super().formatMessage(record) + ">"
    def formatException(self, ei):
        return "failed: " + ei.message()
    def formatStack(self, stack_info):
        return "stack"
    def usesTime(self):
        "time?".print()
        return super().usesTime()
class Loud(Logging.StreamHandler):
    def handle(self, record):
        ("handle", record.msg).print()
        return super().handle(record)
    def filter(self, record):
        "filter".print()
        return super().filter(record)
    def format(self, record):
        return super().format(record).upper()
    def flush(self):
        "flush".print()
        super().flush()
    def handleError(self, record):
        ("error", record.msg).print()
    def close(self):
        "close".print()
        super().close()
class Swap(Logging.Filter):
    def filter(self, record):
        return Logging.makeLogRecord({"msg": "swapped " + record.getMessage()})
class App(Logging.Logger):
    def handle(self, record):
        ("logger", record.levelname).print()
        super().handle(record)
    def filter(self, record):
        return record.msg != "drop"
    def isEnabledFor(self, level):
        return level != Logging.CRITICAL
    def getEffectiveLevel(self):
        return Logging.DEBUG
out = Io.StringIO()
app = App("app")
loud = Loud(out)
loud.setFormatter(Style("%(message)s"))
app.addHandler(loud)
app.warning("one")
app.warning("drop")
app.critical("no")
app.debug("deep")
app.warning("%s %s", "a")
app.warning("two", stack_info=True)
Try(lambda: ValueError.raise_("bad")).except_(ValueError, lambda e: app.exception("three")).run()
loud.addFilter(Swap())
app.warning("four")
loud.close()
out.getvalue().repr().print()
""",
    ),
    "io": (
        """
import contextlib, csv, io, json, logging, urllib.request, pickle, configparser
class Loud(io.StringIO):
    def __init__(self, name):
        super().__init__()
        self.name_ = name
        self.count = 0
    def write(self, s):
        self.count += 1
        return super().write(s.upper())
    def flush(self):
        print("flush")
        super().flush()
def show(f):
    print(repr(f.getvalue()), f.count)
a = Loud("x")
print("abc 1", file=a)
print("d", end="", file=a, flush=True)
show(a)
a = Loud("x")
with contextlib.redirect_stdout(a):
    print("hello")
show(a)
a = Loud("x")
csv.writer(a).writerow(["a", "b"])
show(a)
a = Loud("x")
json.dump({"k": [1, "a"]}, a)
print(repr(a.getvalue()))
a = Loud("x")
a.writelines(["a\\n", "b"])
show(a)
a = Loud("x")
h = logging.StreamHandler(a)
h.emit(logging.makeLogRecord({"msg": "m"}))
show(a)
a = Loud("x")
c = configparser.ConfigParser()
c.read_dict({"s": {"k": "v"}})
c.write(a)
show(a)
class Numbered(io.StringIO):
    def readline(self, size=-1):
        line = super().readline(size)
        return "> " + line if line else line
    def close(self):
        print("closed")
        super().close()
with Numbered("a\\nb\\n") as n:
    print(list(csv.reader(n)))
class Counted(io.BytesIO):
    def write(self, b):
        print("bytes", type(b).__name__ == "bytes", len(b))
        return super().write(b)
    def read(self, n=-1):
        print("read", n)
        return super().read(n)
b = Counted(b"xy")
print(b.read(), b.getvalue())
w = io.TextIOWrapper(b, "utf-8")
w.write("é")
w.flush()
print(b.getvalue())
class Head(urllib.request.Request):
    def get_method(self):
        return "HEAD " + super().get_method()
print(Head("http://a/").get_method())
""",
        """
class Loud(Io.StringIO):
    def __init__(self, name):
        super().__init__()
        self.name_ = name
        self.count = 0
    def write(self, s):
        self.count += 1
        return super().write(s.upper())
    def flush(self):
        "flush".print()
        super().flush()
show = lambda f: (f.getvalue().repr(), f.count).print()
a = Loud("x")
"abc 1".print(file=a)
"d".print(end="", file=a, flush=True)
show(a)
a = Loud("x")
With(lambda: Contextlib.redirect_stdout(a)).do(lambda _: "hello".print())
show(a)
a = Loud("x")
Csv.writer(a).writerow(["a", "b"])
show(a)
a = Loud("x")
Json.dump({"k": [1, "a"]}, a)
a.getvalue().repr().print()
a = Loud("x")
a.writelines(["a\\n", "b"])
show(a)
a = Loud("x")
h = Logging.StreamHandler(a)
h.emit(Logging.makeLogRecord({"msg": "m"}))
show(a)
a = Loud("x")
c = Configparser.ConfigParser()
c.read_dict({"s": {"k": "v"}})
c.write(a)
show(a)
class Numbered(Io.StringIO):
    def readline(self, size=-1):
        line = super().readline(size)
        return (line == "").if_true_if_false(lambda: line, lambda: "> " + line)
    def close(self):
        "closed".print()
        super().close()
n = Numbered("a\\nb\\n")
list(Csv.reader(n)).repr().print()
n.close()
class Counted(Io.BytesIO):
    def write(self, b):
        ("bytes", b.is_instance(bytes), b.len()).print()
        return super().write(b)
    def read(self, n=-1):
        ("read", n).print()
        return super().read(n)
b = Counted(b"xy")
(b.read(), b.getvalue()).print()
w = Io.TextIOWrapper(b, "utf-8")
w.write("é")
w.flush()
b.getvalue().print()
class Head(Urllib.request.Request):
    def get_method(self):
        return "HEAD " + super().get_method()
Head("http://a/").get_method().print()
""",
    ),
    "argparse": (
        """
import argparse
import io
class Refused(Exception):
    pass
class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused(message)
    def format_help(self):
        return "help of " + self.prog + "\\n"
    def format_usage(self):
        return "usage of " + self.prog + "\\n"
    def convert_arg_line_to_args(self, line):
        return super().convert_arg_line_to_args(line)[0].split()
p = Parser(prog="app", fromfile_prefix_chars="@")
p.add_argument("--n", type=int)
tasks = p.add_subparsers(dest="task")
add = tasks.add_parser("add")
add.add_argument("name", nargs="*")
def refusal(args):
    try:
        print(p.parse_args(args))
    except Refused as e:
        print("refused:", str(e))
refusal(["--n", "x"])
refusal(["add", "--m"])
refusal(["@args.txt"])
out = io.StringIO()
p.print_help(out)
p.print_usage(out)
print(repr(out.getvalue()), isinstance(add, Parser), repr(add.format_help()))
class Loose(argparse.ArgumentParser):
    def exit(self, status=0, message=None):
        print("exit", status, message)
    def print_usage(self, file=None):
        print("usage", file is None)
    def print_help(self, file=None):
        print("help", file is None)
    def parse_known_args(self, args=None, namespace=None):
        known, rest = super().parse_known_args(args, namespace)
        print("rest", rest)
        return known, []
    def parse_known_intermixed_args(self, args=None, namespace=None):
        known, rest = super().parse_known_intermixed_args(args, namespace)
        return known, []
q = Loose(prog="loose")
q.add_argument("--n")
print(q.parse_args(["--n", "1", "--other"]))
print(q.parse_intermixed_args(["--n", "1", "--other"], argparse.Namespace(a=1)))
q.parse_args(["-h"])
q.error("no")
""",
        """
class Refused(Exception):
    pass
class Parser(Argparse.ArgumentParser):
    def error(self, message):
        Refused.raise_(message)
    def format_help(self):
        return "help of " + self.prog + "\\n"
    def format_usage(self):
        return "usage of " + self.prog + "\\n"
    def convert_arg_line_to_args(self, line):
        return super().convert_arg_line_to_args(line).at(0).split()
p = Parser(prog="app", fromfile_prefix_chars="@")
p.add_argument("--n", type=int)
tasks = p.add_subparsers(dest="task")
add = tasks.add_parser("add")
add.add_argument("name", nargs="*")
refusal = lambda args: Try(lambda: p.parse_args(args).print()).except_(
    Refused, lambda e: ("refused:", e.message()).print()
).run()
refusal(["--n", "x"])
refusal(["add", "--m"])
refusal(["@args.txt"])
out = Io.StringIO()
p.print_help(out)
p.print_usage(out)
(out.getvalue().repr(), add.is_instance(Parser), add.format_help().repr()).print()
class Loose(Argparse.ArgumentParser):
    def exit(self, status=0, message=None):
        ("exit", status, message).print()
    def print_usage(self, file=None):
        ("usage", file.is_none()).print()
    def print_help(self, file=None):
        ("help", file.is_none()).print()
    def parse_known_args(self, args=None, namespace=None):
        known, rest = super().parse_known_args(args, namespace)
        ("rest", rest).print()
        return (known, [])
    def parse_known_intermixed_args(self, args=None, namespace=None):
        known, rest = super().parse_known_intermixed_args(args, namespace)
        return (known, [])
q = Loose(prog="loose")
q.add_argument("--n")
q.parse_args(["--n", "1", "--other"]).print()
q.parse_intermixed_args(["--n", "1", "--other"], Argparse.Namespace(a=1)).print()
q.parse_args(["-h"])
q.error("no")
""",
    ),
}


@pytest.mark.parametrize("name", _PAIRS)
def test_an_override_runs_where_python_s_does(
    name: str,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (tmp_path / "args.txt").write_text("add a b\nc\n")
    monkeypatch.chdir(tmp_path)
    python, poop = _PAIRS[name]
    exec(compile(python, "python.py", "exec"), {"__name__": "__main__"})  # noqa: S102 — the suite's own program
    theirs = capsys.readouterr().out
    Interpreter().run_source(poop)
    assert capsys.readouterr().out == theirs != ""
