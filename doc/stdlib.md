# The standard library in POOP

Each section below is one part of Python's standard library that POOP puts in scope with no import, shown with a program and what it prints. [`README.md`](../README.md#batteries-included) groups them by area, and [`MIGRATION.md`](../MIGRATION.md) gives the Python → POOP recipe for each.

A program may subclass any class these modules hold, as in Python. An override is the one Python's own methods use, and `super()` reaches theirs ([ADR 334](adr/0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)):

```python
class Quoted(Textwrap.TextWrapper):
    def wrap(self, text):
        return list(super().wrap(text).map(lambda line: "> " + line))


Quoted(width=20).fill("fill is written with wrap, so it quotes too").print()
```

```console
$ poop quoted.py
> fill is written with
> wrap, so it quotes
> too
```

A list or a dict an object keeps is the one it answers, so a change to it changes the object ([ADR 338](adr/0338-a-list-an-object-keeps-is-the-one-it-answers.md)):

```python
request = Urllib.request.Request("http://localhost/")
request.headers.at_put("Authorization", "Bearer x")
request.has_header("Authorization").print()
```

```console
$ poop request.py
True
```

## Async

An `async def` in a class body is a method, `x.await_()` awaits, and `Async` runs the coroutine:

```python
class Page(Object):
    async def fetch(self, n):
        Async.sleep(0.01).await_()
        return n * 2

    async def main(self):
        return Async.gather(self.fetch(1), self.fetch(2)).await_()


Async.run(Page().main()).repr().print()
```

```console
$ poop pages.py
[2, 4]
```

A `Try` guards an await when it is awaited itself. Its block answers the coroutine, and a handler may answer a value or another coroutine:

```python
class Feed(Object):
    async def latest(self):
        ValueError.raise_("offline")

    async def main(self):
        return (
            Try(lambda: self.latest()).except_(ValueError, lambda e: "cached").await_()
        )


Async.run(Feed().main()).print()
```

```console
$ poop feed.py
cached
```

An awaited `Try` is accepted wherever a coroutine is, so `Async.run` and `Async.gather` take one too. Added to `feed.py`, this line prints `cached` a second time:

```python
Async.run(Try(lambda: Feed().latest()).except_(ValueError, lambda e: "cached")).print()
```

`Async.timeout(delay)` is a deadline, entered with `AsyncWith`. A body that outlasts it fails with `TimeoutError`:

```python
class Feed(Object):
    async def slow(self):
        return Async.sleep(1, "fresh").await_()

    async def main(self):
        deadline = AsyncWith(lambda: Async.timeout(0.05)).do(lambda t: self.slow())
        return Try(lambda: deadline).except_(TimeoutError, lambda e: "late").await_()


Async.run(Feed().main()).print()
```

```console
$ poop deadline.py
late
```

`Async` also holds what `asyncio` offers for tasks, synchronization and queues, under `asyncio`'s names: `create_task`, `wait_for`, `wait`, `shield`, `as_completed`, `current_task` and `all_tasks` are messages, and `Task`, `Future`, `Lock`, `Event`, `Condition`, `Semaphore`, `BoundedSemaphore`, `Barrier`, `Queue`, `LifoQueue` and `PriorityQueue` are attributes. A block cannot await, so a consumer is an async method that sends itself again:

```python
class Kitchen(Object):
    async def cook(self, orders, done):
        order = orders.get().await_()
        orders.task_done()
        return (
            (order == None)
            .if_true_if_false(
                lambda: Async.sleep(0, done),
                lambda: self.cook(orders, done + [order.upper()]),
            )
            .await_()
        )

    async def main(self):
        orders = Async.Queue()
        ["soup", "pie", None].do(lambda o: orders.put_nowait(o))
        cook = Async.create_task(self.cook(orders, []), name="cook")
        return Async.wait_for(cook, 1).await_()


Async.run(Kitchen().main()).repr().print()
```

```console
$ poop kitchen.py
['SOUP', 'PIE']
```

A lock is entered with `AsyncWith`, as Python enters it with `async with`: `AsyncWith(lambda: self.lock).do(lambda _: self.add(n))`.

`Async.TaskGroup()` is entered with `AsyncWith` and hands the body the group: `create_task` starts a task in it, and leaving waits for every task. A task that fails cancels the others, and the failures are raised together as an `ExceptionGroup`, which `Try(...).except_star(ValueError, h)` takes apart. `Async.to_thread(block)` runs a block on a thread and answers a coroutine of what it answered ([ADR 270](adr/0270-async-holds-taskgroup-and-to-thread.md)):

```python
class Crawl(Object):
    async def fetch(self, n):
        Async.sleep(0.01 * n).await_()
        return f"page {n}"

    async def start(self, tg):
        self.pages = list([1, 2, 3].map(lambda n: tg.create_task(self.fetch(n))))

    async def main(self):
        AsyncWith(lambda: Async.TaskGroup()).do(lambda tg: self.start(tg)).await_()
        self.pages.do(lambda task: task.result().print())
        Async.to_thread(lambda: "slow work, off the loop").await_().print()


Async.run(Crawl().main())
```

```console
$ poop crawl.py
page 1
page 2
page 3
slow work, off the loop
```

`Async.open_connection(host, port)` answers a reader and a writer, and `Async.start_server(block, host, port)` a `Server` that hands each client its own pair to the block. The reader answers `read`, `readline`, `readexactly` and `readuntil` as coroutines, and walks its lines with `do`; the writer buffers what it is handed until `drain` is awaited ([ADR 271](adr/0271-async-holds-asyncio-s-streams-and-servers.md)):

```python
class Echo(Object):
    async def shout(self, reader, writer):
        writer.write(reader.readline().await_().upper())
        writer.drain().await_()
        writer.close()

    async def main(self):
        server = Async.start_server(self.shout, "127.0.0.1", 0).await_()
        port = server.sockets.at(0).at(1)
        pair = Async.open_connection("127.0.0.1", port).await_()
        pair.at(1).write(b"hello\n")
        pair.at(0).readline().await_().print()
        server.close()
        server.wait_closed().await_()


Async.run(Echo().main())
```

```console
$ poop echo.py
b'HELLO\n'
```

`Async.create_subprocess_exec(program, *args)` and `Async.create_subprocess_shell(cmd)` run another program and answer a `Process`, whose pipes are those streams when they are `Async.subprocess.PIPE`; `communicate(input)` answers what the child wrote ([ADR 272](adr/0272-async-holds-asyncio-s-subprocesses.md)):

```python
class Child(Object):
    async def main(self):
        p = Async.create_subprocess_exec(
            "tr",
            "a-z",
            "A-Z",
            stdin=Async.subprocess.PIPE,
            stdout=Async.subprocess.PIPE,
        ).await_()
        p.communicate(b"quiet").await_().at(0).print()
        p.returncode.print()


Async.run(Child().main())
```

```console
$ poop child.py
b'QUIET'
0
```

## Math

Python's `math` module is `Math`, in scope with no import. Its constants are attributes and its functions are messages:

```python
radius = 2
area = Math.pi * radius**2
area.print()
Math.sqrt(area).print()
Math.hypot(3, 4).print()
```

```console
$ poop circle.py
12.566370614359172
3.5449077018110318
5.0
```

## Random

Python's `random` module is `Random`, in scope with no import. Its functions are messages, and `shuffle` reorders a list in place:

```python
Random.seed(7)
Random.randint(1, 6).print()
Random.choice(["rock", "paper", "scissors"]).print()
deck = list(range(1, 6))
Random.shuffle(deck)
deck.print()
```

```console
$ poop dice.py
3
rock
2 3 5 1 4
```

## Statistics

Python's `statistics` module is `Statistics`, in scope with no import. Its functions are messages, and `NormalDist` is a class on it:

```python
grades = [7.5, 8.0, 6.5, 9.0, 8.0]
Statistics.mean(grades).print()
Statistics.median(grades).print()
Statistics.mode(grades).print()
Statistics.stdev(grades).print()
Statistics.NormalDist(100, 15).cdf(130).print()
```

```console
$ poop grades.py
7.8
8.0
8.0
0.9082951062292475
0.9772498680518208
```

A `Decimal` or a `Fraction` keeps its kind, as in Python, and `Math` takes either as a real number:

```python
prices = [Decimal("19.99"), Decimal("5.01"), Decimal("12.50")]
Statistics.mean(prices).print()
Math.floor(Statistics.median(prices)).print()
Statistics.mean([Fraction(1, 3), Fraction(1, 6)]).print()
```

```console
$ poop prices.py
12.5
12
1/4
```

## Re

Python's `re` module is `Re`, in scope with no import. Its flags are attributes, its functions are messages, and a match answers what Python's `re.Match` answers:

```python
m = Re.search("(?P<user>\\w+)@(?P<host>\\w+)", "mail me@home")
m.group("user").print()
m.span().print()
Re.sub("\\d", lambda d: "#", "pin 1234").print()
Re.findall("O", "foo", Re.IGNORECASE).print()
```

```console
$ poop mail.py
me
5 12
pin ####
o o
```

## Json

Python's `json` module is `Json`, in scope with no import. `Json.loads` answers POOP values, and `Json.dumps` takes them back to text:

```python
order = Json.loads('{"item": "poop", "qty": 2, "tags": ["new"]}')
order.at("qty").print()
order.at("tags").append("gift")
Json.dumps(order, sort_keys=True).print()
```

```console
$ poop order.py
2
{"item": "poop", "qty": 2, "tags": ["new", "gift"]}
```

`Json.dump` and `Json.load` write to and read from a file, and `Json.JSONEncoder` is a class a program subclasses, as in Python, to give its own values a JSON form:

```python
class Money(object):
    def __init__(self, cents):
        self.cents = cents


class MoneyEncoder(Json.JSONEncoder):
    def default(self, o):
        fallback = super().default
        return o.is_instance(Money).if_true_if_false(
            lambda: {"cents": o.cents}, lambda: fallback(o)
        )


order = Path("order.json")
With(lambda: order.open("w")).do(
    lambda f: Json.dump({"item": "poop", "price": Money(250)}, f, cls=MoneyEncoder)
)
With(lambda: order.open()).do(lambda f: Json.load(f)).at("price").print()
```

```console
$ poop money.py
{'cents': 250}
```

A flag takes an `int` as well as a `bool`, as in Python, so `sort_keys=1` sorts and `sort_keys=0` does not. This holds for the flags of every mirror:

```python
Json.dumps({"b": 1, "a": 2}, sort_keys=1).print()
Json.dumps({"b": 1, "a": 2}, sort_keys=0).print()
```

```console
$ poop flags.py
{"a": 2, "b": 1}
{"b": 1, "a": 2}
```

## Decimal

Python's `Decimal` is `Decimal`, in scope with no import. It is the type, and its class holds the rest of `decimal`: the rounding constants, the contexts and the signals.

```python
price = Decimal("19.99")
total = price * 3
total.print()
(total * Decimal("0.07")).quantize(
    Decimal("0.01"), rounding=Decimal.ROUND_HALF_UP
).print()
(Decimal("0.1") + Decimal("0.2") == Decimal("0.3")).print()
Decimal.getcontext().prec = 4
(Decimal(1) / 7).print()
```

```console
$ poop price.py
59.97
4.20
True
0.1429
```

## Textwrap

Python's `textwrap` module is `Textwrap`, in scope with no import. Its functions are messages, and `TextWrapper` is a class on it:

```python
note = (
    "POOP is a Python interpreter where every operation is a message sent to an object."
)
Textwrap.fill(note, width=32).print()
Textwrap.shorten(note, width=40).print()
Textwrap.indent("first\nsecond\n", "> ").print()
```

```console
$ poop note.py
POOP is a Python interpreter
where every operation is a
message sent to an object.
POOP is a Python interpreter where [...]
> first
> second

```

## Path

Python's `pathlib.Path` is `Path`, in scope with no import. It reads and writes files as Python does, with no sandbox. Python's properties are attributes, as in Python (`p.suffix`), and `open` answers a file that `With` closes:

```python
notes = Path("notes.txt")
notes.write_text("one\ntwo\n")
notes.suffix.print()
With(lambda: notes.open()).do(lambda f: f.do(lambda line: line.strip().print()))
Try(lambda: Path("nope.txt").read_text()).except_(
    FileNotFoundError, lambda e: e.message().print()
).run()
notes.unlink()
```

```console
$ poop files.py
.txt
one
two
No such file or directory: 'nope.txt'
```

## Glob

Python's `glob` module is `Glob`, in scope with no import. It finds the names on the disk that match a shell-style pattern, as `Path` reads the disk, with no sandbox; `**` walks subdirectories when `recursive` is true:

```python
Path("src/pkg").mkdir(parents=True)
Path("src/main.py").touch()
Path("src/pkg/util.py").touch()
Path("notes.txt").touch()
Glob.glob("*.txt").print()
Glob.glob("**/*.py", recursive=True).sorted().print()
Glob.glob("*.py", root_dir=Path("src")).print()
Glob.iglob("src/*.py").do(lambda name: name.print())
Glob.escape("report[2026].txt").print()
```

```console
$ poop tree.py
notes.txt
src/main.py src/pkg/util.py
main.py
src/main.py
report[[]2026].txt
```

## ElementTree

Python's `xml.etree.ElementTree`, the module a program imports as `ET`, is `ElementTree`, in scope with no import. An `Element` is a collection of its children, its `tag`, `text`, `tail` and `attrib` are attributes, and a document is read from and written to the disk by name, by `Path` or through an open file:

```python
root = ElementTree.fromstring(
    '<inventory><item sku="A1">pen</item><item sku="B2">ink</item></inventory>'
)
root.findall("item").do(lambda item: (item.get("sku") + " " + item.text).print())
item = ElementTree.SubElement(root, "item", sku="C3")
item.text = "clip"
root.at(0).attrib.at_put("sku", "A9")
root.len().print()
ElementTree.tostring(root.at(0), encoding="unicode").print()
ElementTree.indent(root)
ElementTree.ElementTree(root).write(Path("inventory.xml"), encoding="utf-8")
ElementTree.parse(Path("inventory.xml")).find("item[@sku='C3']").text.print()
Try(lambda: ElementTree.fromstring("<a>")).except_(
    ElementTree.ParseError, lambda e: e.message().print()
).run()
```

```console
$ poop inventory.py
A1 pen
B2 ink
3
<item sku="A9">pen</item>
clip
no element found: line 1, column 3
```

Parsing is CPython's `expat`: an entity that expands past its amplification limit (the "billion laughs") is refused with `ParseError`, and an external entity is never fetched, so a document from elsewhere is as safe to parse as it is in Python. The error's `position` is a `(line, column)` tuple, and its `code` is `expat`'s number for what is wrong.

`XMLPullParser` reads a document that arrives in parts, as from a socket. It is fed what there is so far, and answers the events met since it was last asked, without waiting for more ([ADR 370](adr/0370-elementtree-holds-xmlpullparser.md)):

```python
parser = ElementTree.XMLPullParser(["start", "end"])
["<log><line>on", "e</line><li", "ne>two</line>"].do(
    lambda part: [
        parser.feed(part),
        parser.read_events().do(
            lambda event, each: (event, each.tag, each.text).print()
        ),
        "--".print(),
    ]
)
```

```console
$ poop feed.py
start log None
start line None
--
end line one
--
start line two
end line two
--
```

## String

Python's `string` module is `String`, in scope with no import. It is not the type of a string, which is still `str`. Its constants are attributes, `capwords` is a message, and `Template` and `Formatter` are classes on it:

```python
bill = String.Template("$name owes $$$amount")
bill.substitute(name="Ann", amount=12).print()
String.capwords("the quick  brown fox").print()
String.digits.print()
String.Formatter().format("{0:>6}|{0:<6}|", "poop").print()
```

```console
$ poop bill.py
Ann owes $12
The Quick Brown Fox
0123456789
  poop|poop  |
```

## Fraction

Python's `Fraction` is `Fraction`, in scope with no import. With an `int` it stays exact; with a `float` it answers a `float`, as in Python:

```python
half = Fraction(1, 2)
third = Fraction("1/3")
(half + third).print()
(half * 3).print()
(half + 0.25).print()
Fraction.from_float(0.1).limit_denominator(10).print()
(half + third).numerator.print()
```

```console
$ poop half.py
5/6
3/2
0.75
1/10
5
```

## Enum

Python's `enum` module is in scope with no import, as the six names a program imports from it: `Enum`, `IntEnum`, `StrEnum`, `Flag`, `IntFlag` and `auto`. An enum is declared as in Python, and its members answer messages:

```python
class Color(Enum):
    RED = auto()
    GREEN = auto()


class Perm(Flag):
    R = 4
    W = 2
    X = 1


Color.RED.print()
Color(2).name.print()
Color.do(lambda c: c.value.print())
list(Color.map(lambda c: c.name.lower())).print()
(Perm.R | Perm.W).print()
(Perm.R | Perm.W).includes(Perm.X).print()
```

```console
$ poop colors.py
Color.RED
GREEN
1
2
red green
Perm.R|W
False
```

`Enum` also answers the rest a class body or a decorator takes from the module: `Enum.unique` and `Enum.verify` check an enum as it is defined, and `Enum.nonmember` and `Enum.member` say what of the class body is a member:

```python
@Enum.verify(Enum.UNIQUE, Enum.CONTINUOUS)
class Level(IntEnum):
    LOW = 1
    HIGH = 2
    LIMIT = Enum.nonmember(10)


class Shape(Enum):
    @Enum.member
    def square(side):
        return side * side


Level.list().print()
Level.LIMIT.print()
Shape.square.value(3).print()
Try(lambda: Enum.unique(Enum("Size", {"S": 1, "SMALL": 1}))).except_(
    ValueError, lambda e: e.message().print()
).run()
```

```console
$ poop levels.py
1 2
10
9
duplicate values found in <enum 'Size'>: SMALL -> S
```

A flag built by a call takes a `boundary`, which says what becomes of the bits no member names, and `Enum.show_flag_values` answers the bits of a flag:

```python
Loose = Flag("Loose", "R W", boundary=Enum.CONFORM)
Loose(9).print()
Enum.show_flag_values(Loose.R | Loose.W).print()
```

```console
$ poop flags.py
Loose.R
1 2
```

## Heapq

Python's `heapq` module is `Heapq`, in scope with no import. A heap is a plain `list`, and `Heapq`'s messages change it in place:

```python
tasks = []
Heapq.heappush(tasks, (2, "write docs"))
Heapq.heappush(tasks, (1, "fix bug"))
Heapq.heappush(tasks, (3, "refactor"))
Heapq.heappop(tasks).print()
Heapq.nsmallest(2, [7, 3, 9, 1]).print()
Heapq.nlargest(1, ["kiwi", "banana", "fig"], key=lambda s: s.len()).print()
list(Heapq.merge([1, 4, 7], [2, 5, 8])).print()
```

```console
$ poop tasks.py
1 fix bug
1 3
banana
1 2 4 5 7 8
```

## Itertools

Python's `itertools` module is `Itertools`, in scope with no import. Each of its functions answers a lazy iterator, walked only as far as the program asks, so an infinite one prints without hanging:

```python
words = ["apple", "avocado", "banana", "blueberry", "cherry"]
Itertools.groupby(words, key=lambda w: w.at(0)).do(
    lambda letter, group: (letter, list(group)).print()
)
list(Itertools.pairwise([1, 4, 9])).print()
list(Itertools.accumulate([3, 1, 4])).print()
list(Itertools.islice(Itertools.count(10, 5), 3)).print()
Itertools.count().print()
```

```console
$ poop fruit.py
a ['apple', 'avocado']
b ['banana', 'blueberry']
c ['cherry']
(1, 4) (4, 9)
3 4 8
10 15 20
count(0)
```

## Bisect

Python's `bisect` module is `Bisect`, in scope with no import. Its messages search any sorted sequence, a program's own class with `__getitem__` included, and `insort` keeps a `list` sorted in place:

```python
scores = [60, 70, 80, 90]
"FDCBA".at(Bisect.bisect(scores, 85)).print()
ranking = [3, 8, 15]
Bisect.insort(ranking, 10)
ranking.print()
Bisect.bisect_left(ranking, 8).print()
people = [("ann", 20), ("bob", 31), ("cid", 45)]
Bisect.bisect(people, 30, key=lambda p: p.at(1)).print()
Bisect.bisect(range(0, 100, 10), 35).print()
```

```console
$ poop grades.py
B
3 8 10 15
1
1
4
```

## Fnmatch

Python's `fnmatch` module is `Fnmatch`, in scope with no import. Its messages match names against shell-style patterns (`*`, `?`, `[seq]`, `[!seq]`), and `translate` answers the `re` pattern a program can hand to `Re`:

```python
files = ["poop.py", "notes.txt", "test_poop.py", "README.md"]
Fnmatch.filter(files, "*.py").print()
Fnmatch.filterfalse(files, "*.py").print()
Fnmatch.fnmatch("test_poop.py", "test_*").print()
Fnmatch.fnmatchcase("README.md", "*.MD").print()
Re.match(Fnmatch.translate("test_*.py"), "test_poop.py").is_none().print()
```

```console
$ poop patterns.py
poop.py test_poop.py
notes.txt README.md
True
False
False
```

## Dates and times

Python's `datetime` types are `Date`, `Time`, `DateTime`, `TimeDelta` and `TimeZone`, in scope with no import. Calling one builds a value, and its methods are messages:

```python
start = Date(2026, 12, 7)
(start + TimeDelta(days=30)).print()
(Date(2027, 1, 1) - start).days.print()
start.strftime("%d/%m/%Y").print()
meeting = DateTime(2026, 12, 7, 9, 30, tzinfo=TimeZone(TimeDelta(hours=-3)))
meeting.astimezone(TimeZone.utc).print()
```

```console
$ poop dates.py
2027-01-06
25
07/12/2026
2026-12-07 12:30:00+00:00
```

A `TimeZone` is one fixed offset. A zone with daylight saving time is a `ZoneInfo`, Python's `zoneinfo`, read from the machine's tz database:

```python
sp = ZoneInfo("America/Sao_Paulo")
DateTime(2018, 1, 15, 12, tzinfo=sp).tzname().print()
DateTime(2018, 7, 15, 12, tzinfo=sp).tzname().print()
DateTime(2026, 12, 7, 12, tzinfo=TimeZone.utc).astimezone(sp).print()
sp.key.print()
ZoneInfo.available_timezones().includes("Europe/Lisbon").print()
```

```console
$ poop zones.py
-02
-03
2026-12-07 09:00:00-03:00
America/Sao_Paulo
True
```

### The clock

`Time` also holds Python's `time` module. Its functions are class-side messages and its constants class attributes, while a `Time` value keeps `datetime.time`'s methods. `Time.sleep` blocks the thread that sends it, as Python's does; inside an async method, `Async.sleep` is the one that lets other tasks run:

```python
start = Time.perf_counter()
Time.sleep(0.1)
(Time.perf_counter() - start >= 0.1).print()
epoch = Time.gmtime(0)
epoch.tm_year.print()
Time.strftime("%Y-%m-%d %H:%M", epoch).print()
Time(9, 30).strftime("%H:%M").print()
DateTime(2026, 12, 8, 9, 30).timetuple().tm_yday.print()
```

```console
$ poop clock.py
True
1970
1970-01-01 00:00
09:30
342
```

## Email

Python's `email` package is `Email`, in scope with no import. Its functions are messages, and its submodules are attributes, as in Python: `Email.message.EmailMessage`, `Email.parser`, `Email.policy.default`, `Email.utils`, `Email.errors`. A message's headers are its collection (`msg.at("Subject")` is `msg["Subject"]`), a file is read and written through `Path`, and `Smtplib` sends a message.

```python
msg = Email.message.EmailMessage()
msg.at_put("From", Email.utils.formataddr(("Ana", "ana@example.com")))
msg.at_put("To", "bob@example.com")
msg.at_put("Subject", "Relatório")
msg.set_content("Segue o relatório.\n")
msg.add_attachment(b"1,2\n", maintype="text", subtype="csv", filename="dados.csv")
Path("out.eml").write_bytes(msg.as_bytes())
back = Email.message_from_bytes(
    Path("out.eml").read_bytes(), policy=Email.policy.default
)
back.at("Subject").print()
Email.utils.parseaddr(back.at("From")).print()
back.get_body(["plain"]).get_content().print(end="")
back.iter_attachments().do(lambda part: part.get_filename().print())
Try(lambda: msg.at_put("Cc", "x@y.com\nBcc: z@w.com")).except_(
    ValueError, lambda e: e.message().print()
).run()
```

```console
$ poop mail.py
Relatório
Ana ana@example.com
Segue o relatório.
dados.csv
Header values may not contain linefeed or carriage return characters
```

A header value with a line break is refused, as Python refuses it, so text from elsewhere cannot add a header of its own.

A policy's `header_factory` and `message_factory`, and a program's content manager, an object answering `get_content(msg, ...)` and `set_content(msg, obj, ...)`, are called with POOP messages and values ([ADR 243](adr/0243-email-calls-back-with-poop-values.md)).

## Secrets

Python's `secrets` module is `Secrets`, in scope with no import. Its functions are messages and draw from the operating system's source, so a token is safe to hand out where `Random`'s draws are not:

```python
token = Secrets.token_urlsafe(16)
token.len().print()
Secrets.token_hex(4).len().print()
(Secrets.randbelow(6) < 6).print()
Secrets.compare_digest(token, token).print()
```

```console
$ poop tokens.py
22
8
True
True
```

## Collections

Python's `collections` module is in scope with no import, as the six names a program imports from it: `Counter`, `deque`, `defaultdict`, `OrderedDict`, `namedtuple` and `ChainMap`. Each one is a collection like any other, and a named tuple's fields are attributes, as in Python:

```python
words = "the cat and the hat and the bat".split()
Counter(words).most_common(2).print()

by_letter = defaultdict(list)
words.do(lambda w: by_letter.at(w.at(0)).append(w))
by_letter.at("h").print()

recent = deque(maxlen=3)
range(5).do(lambda n: recent.append(n))
recent.print()

Point = namedtuple("Point", "x y")
p = Point(3, 4)
(p.x * p.y).print()
p.replace(y=0).repr().print()

settings = ChainMap({"color": "blue"}, {"color": "red", "size": "M"})
settings.at("size").print()
settings.at("color").print()
```

```console
$ poop words.py
('the', 3) ('and', 2)
hat
2 3 4
12
Point(x=3, y=0)
M
blue
```

## Base64

Python's `base64` module is `Base64`, in scope with no import. Its functions take bytes and answer bytes:

```python
token = Base64.urlsafe_b64encode("olá, poop".encode(), padded=False)
token.print()
Base64.urlsafe_b64decode(token).decode().print()
Base64.b16encode(b"\x00\xff").print()
```

```console
$ poop token.py
b'b2zDoSwgcG9vcA'
olá, poop
b'00FF'
```

## Hashlib

Python's `hashlib` module is `Hashlib`, in scope with no import. A constructor answers a hash object with Python's methods:

```python
h = Hashlib.sha256("poop".encode())
h.hexdigest().print()
h.update(b" & more")
h.hexdigest().slice(0, 12).print()
Hashlib.blake2b(b"poop", digest_size=8).hexdigest().print()
Hashlib.shake_128(b"poop").hexdigest(6).print()
```

```console
$ poop digest.py
12e90b8e74f20fc0a7274cff9fcbae14592db12292757f1ea0d7503d30799fd2
8a8032d7f585
9ad3469932de7b65
ac96b0c122ba
```

## Hmac

Python's `hmac` module is `Hmac`, in scope with no import. The digest is named by a `str` or by one of `Hashlib`'s constructors:

```python
key = b"secret"
h = Hmac.new(key, b"poop", "sha256")
h.hexdigest().print()
tag = Hmac.digest(key, b"poop", Hashlib.sha256)
Hmac.compare_digest(tag, h.digest()).print()
```

```console
$ poop sign.py
cfce555c8920da38ba5e65671c576098615f2b1214eda84fdd75f7b1682bd1f2
True
```

## Uuid

Python's `uuid` module is `Uuid`, in scope with no import. Its generators answer a `UUID` whose fields are attributes, as Python's are:

```python
key = Uuid.uuid5(Uuid.NAMESPACE_URL, "https://example.com/poop")
key.print()
key.version.print()
key.urn.print()
(Uuid.UUID(key.hex) == key).print()
Uuid.uuid4().version.print()
```

```console
$ poop keys.py
8791dd00-c243-50e2-9a8f-ec4192fe5c30
5
urn:uuid:8791dd00-c243-50e2-9a8f-ec4192fe5c30
True
4
```

## Zlib

Python's `zlib` module is `Zlib`, in scope with no import. Its constants are attributes, its functions are messages of the class, and `compressobj` and `decompressobj` answer stream objects that take the data one piece at a time:

```python
text = b"to be or not to be " * 20
packed = Zlib.compress(text, 9)
packed.len().print()
(Zlib.decompress(packed) == text).print()
Zlib.crc32(b"hello").print()
stream = Zlib.compressobj()
data = stream.compress(b"one ") + stream.compress(b"two") + stream.flush()
unpacker = Zlib.decompressobj()
unpacker.decompress(data + b"extra").print()
unpacker.eof.print()
unpacker.unused_data.print()
```

```console
$ poop pack.py
29
True
907060870
b'one two'
True
b'extra'
```


## Csv

Python's `csv` module is `Csv`, in scope with no import. A reader reads any collection of lines, and a writer writes to any object that answers `write`:

```python
Csv.reader(["name,city", 'Ana,"Rio, RJ"']).do(lambda row: row.repr().print())


class Out(Object):
    def write(self, line):
        line.print(end="")


out = Csv.writer(Out(), quoting=Csv.QUOTE_NONNUMERIC, lineterminator="\n")
out.writerow(["total", 3])
people = Csv.DictReader(["name,age", "Ana,30"])
people.do(lambda person: person.at("age").print())
people.fieldnames.repr().print()
```

```console
$ poop people.py
['name', 'city']
['Ana', 'Rio, RJ']
"total",3
30
['name', 'age']
```

## Dataclasses

Python's `dataclasses` module is in scope with no import. A class takes `@dataclass`, bare or with its options, and `field`, `KW_ONLY` and `InitVar` work in its body as in Python. The module's functions are messages of `Dataclasses`:

```python
@dataclass(order=True)
class Card(Object):
    rank: int
    suit: str = "spades"
    tags: list = field(default_factory=list, repr=False)


ace = Card(14)
ace.print()
(Card(2) < ace).print()
ace.replace(suit="hearts").print()
Dataclasses.asdict(ace).print()
```

```console
$ poop cards.py
Card(rank=14, suit='spades')
True
Card(rank=14, suit='hearts')
{'rank': 14, 'suit': 'spades', 'tags': []}
```

## SimpleNamespace

Python's `types.SimpleNamespace` is `SimpleNamespace`, in scope with no import: an object that holds what it is given, under the names it is given ([ADR 369](adr/0369-simplenamespace-is-injected-under-its-own-name.md)). It is built from names, from a `dict` or from pairs, so `Json` reads an object as one:

```python
point = SimpleNamespace(x=1, y=2)
point.x += 10
point.label = "start"
point.print()
(point == SimpleNamespace({"x": 11, "y": 2, "label": "start"})).print()
Copy.replace(point, y=0).print()
reply = Json.loads('{"user": {"name": "Ana"}}', object_hook=SimpleNamespace)
reply.user.name.print()
```

```console
$ poop point.py
namespace(x=11, y=2, label='start')
True
namespace(x=11, y=0, label='start')
Ana
```

An attribute is the program's under any name, so `reply.user.name` is the value and not the message. Use a `@dataclass` for an object whose fields are known, and a `SimpleNamespace` for one whose fields are data.

## Argparse

Python's `argparse` module is `Argparse`, in scope with no import. The words after the program's file are the program's arguments, as with `python3`, and `parse_args()` reads them; each argument's value is an attribute of the namespace it answers. A `type` is any block or class a program can call with the text. `poop`'s own options are read wherever they stand, so a program's `--help` goes after `--`:

```python
parser = Argparse.ArgumentParser(description="Greets people.")
parser.add_argument("name", help="who to greet")
parser.add_argument("-n", "--times", type=int, default=1)
parser.add_argument("--shout", action="store_true")
args = parser.parse_args()
greeting = "hello " + args.name
range(args.times).do(
    lambda _: args.shout.if_true_if_false(
        lambda: greeting.upper(), lambda: greeting
    ).print()
)
```

```console
$ poop greet.py ana -n 2 --shout
HELLO ANA
HELLO ANA
$ poop greet.py
usage: greet.py [-h] [-n TIMES] [--shout] name
greet.py: error: the following arguments are required: name
$ poop greet.py -- --help
usage: greet.py [-h] [-n TIMES] [--shout] name

Greets people.

positional arguments:
  name               who to greet

options:
  -h, --help         show this help message and exit
  -n, --times TIMES
  --shout
```

A usage error and `--help` end the program as they end a Python one, with status 2 and 0, by raising `SystemExit`, which `except_(SystemExit, …)` catches. With `exit_on_error=False`, a parse error is raised as `Argparse.ArgumentError` instead, which `Try` catches.

An argument that does more than hold its value is a subclass of `Argparse.Action`, passed as `action=`. Its `__call__` runs when the argument is met:

```python
class Pair(Argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        values.includes("=").if_false(
            lambda: Argparse.ArgumentError(self, "write KEY=VALUE").raise_()
        )
        namespace.set_attr(self.dest, tuple(values.split("=", 1)))


parser = Argparse.ArgumentParser()
parser.add_argument("--set", action=Pair, metavar="KEY=VALUE")
parser.parse_args().print()
```

```console
$ poop set.py --set color=red
Namespace(set=('color', 'red'))
$ poop set.py --set color
usage: set.py [-h] [--set KEY=VALUE]
set.py: error: argument --set: write KEY=VALUE
```

## Logging

Python's `logging` module is `Logging`, in scope with no import. Its functions are messages of the class, its levels are attributes (`Logging.INFO`), and its classes are attributes a program builds and subclasses: `Logging.Handler`, `Logging.StreamHandler`, `Logging.FileHandler`, `Logging.Formatter`, `Logging.Filter`, `Logging.LoggerAdapter`. `Logging.handlers` and `Logging.config` hold the names of Python's two submodules. A record names the program's own line, and a logged exception shows the program's own frames:

```python
Logging.basicConfig(level=Logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = Logging.getLogger("app")
log.info("starting with %d workers", 4)
log.debug("not shown: the level is INFO")


class Shout(Logging.Handler):
    def emit(self, record):
        self.format(record).upper().print()


audit = Logging.getLogger("app.audit")
audit.propagate = False
audit.addHandler(Shout())
audit.warning("user %s logged in", "ana")

Try(lambda: 1 / 0).except_(ZeroDivisionError, lambda e: log.exception("failed")).run()
```

```console
$ poop app.py
INFO app: starting with 4 workers
USER ANA LOGGED IN
ERROR app: failed
Traceback (most recent call last):
  File "app.py", line 17, in <block>
    Try(lambda: 1 / 0).except_(ZeroDivisionError, lambda e: log.exception("failed")).run()
                ~~^~~
ZeroDivisionError: division by zero
```

A filter can add a field of its own to each record, and a format reads it. A setting of a handler or a formatter, as `terminator` or `default_time_format`, can be written in a class body ([ADR 339](adr/0339-a-class-body-and-a-record-hold-what-python-lets-them-hold.md)):

```python
class Where(Logging.Filter):
    def filter(self, record):
        record.ip = "10.0.0.1"
        return True


class Dotted(Logging.StreamHandler):
    terminator = " ... "


out = Io.StringIO()
handler = Dotted(out)
handler.addFilter(Where())
handler.setFormatter(Logging.Formatter("%(ip)s %(message)s"))
log = Logging.getLogger("door")
log.addHandler(handler)
log.warning("knock")
log.warning("knock again")
log.handlers.clear()
(out.getvalue() + "done").print()
```

```console
$ poop door.py
10.0.0.1 knock ... 10.0.0.1 knock again ... done
```

A `LoggerAdapter` adds the same context to every message. Its `extra` fills the format's fields, and a subclass's `process` changes the message itself:

```python
class Request(Logging.LoggerAdapter):
    def process(self, msg, kwargs):
        return (f"[{self.extra.at('id')}] {msg}", kwargs)


Logging.basicConfig(level=Logging.INFO, format="%(levelname)s %(message)s")
log = Request(Logging.getLogger("web"), {"id": "7f3"})
log.info("GET %s", "/home")
log.warning("slow")
```

```console
$ poop web.py
INFO [7f3] GET /home
WARNING [7f3] slow
```

`Logging.handlers` holds the handlers of Python's `logging.handlers` ([ADR 359](adr/0359-logging-holds-handlers.md)). A `RotatingFileHandler` starts another file before this one grows past `maxBytes`, and keeps the last `backupCount`:

```python
log = Logging.getLogger("app")
log.propagate = False
rotating = Logging.handlers.RotatingFileHandler("app.log", maxBytes=40, backupCount=2)
rotating.setFormatter(Logging.Formatter("%(levelname)s %(message)s"))
log.addHandler(rotating)
range(5).do(lambda n: log.warning("request %d", n))
rotating.close()
("app.log", "app.log.1", "app.log.2").do(
    lambda name: (name, Path(name).read_text().splitlines()).print()
)
```

```console
$ poop rotate.py
app.log ['WARNING request 4']
app.log.1 ['WARNING request 2', 'WARNING request 3']
app.log.2 ['WARNING request 0', 'WARNING request 1']
```

A `QueueHandler` leaves each record on a queue, and a `QueueListener` writes it on a thread of its own, so a slow handler never holds the program back:

```python
queue = Queue.Queue()
log = Logging.getLogger("web")
log.propagate = False
log.addHandler(Logging.handlers.QueueHandler(queue))
listener = Logging.handlers.QueueListener(queue, Logging.FileHandler("web.log"))
With(lambda: listener).do(lambda _: log.warning("written by the listener's thread"))
Path("web.log").read_text().strip().print()
```

```console
$ poop web.py
written by the listener's thread
```

`Logging.config.dictConfig` builds the handlers a configuration describes. A text names a class the program has in scope, by Python's name or by POOP's, and `__main__` is the program itself ([ADR 360](adr/0360-logging-config-finds-what-a-text-names-in-the-program.md)). `fileConfig` reads the same from an INI file:

```python
class Shout(Logging.Handler):
    def __init__(self, mark):
        super().__init__()
        self.mark = mark

    def emit(self, record):
        (self.format(record).upper() + self.mark).print()


Logging.config.dictConfig(
    {
        "version": 1,
        "formatters": {"short": {"format": "%(name)s: %(message)s"}},
        "handlers": {
            "out": {
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stdout",
                "formatter": "short",
            },
            "loud": {
                "class": "__main__.Shout",
                "mark": "!",
                "formatter": "short",
                "level": "ERROR",
            },
        },
        "root": {"level": "INFO", "handlers": ["out", "loud"]},
    }
)
log = Logging.getLogger("db")
log.info("connected")
log.error("lost")
```

```console
$ poop db.py
db: connected
db: lost
DB: LOST!
```

## Gzip

Python's `gzip` module is `Gzip`, in scope with no import. `Gzip.open` answers the same `File` that `Path.open` answers, so a compressed file is read and written like any other, and `compress` and `decompress` work on `bytes`:

```python
log = Path("app.log.gz")
With(lambda: Gzip.open(log, "wt")).do(lambda f: f.write("started\nstopped\n"))
With(lambda: Gzip.open(log, "rt")).do(lambda f: f.do(lambda line: line.strip().print()))
packed = Gzip.compress(b"hello " * 100)
packed.len().print()
Gzip.decompress(packed).len().print()
log.unlink()
```

```console
$ poop logs.py
started
stopped
32
600
```

## Tomllib

Python's `tomllib` module is `Tomllib`, in scope with no import. `loads` reads a TOML `str` and `load` reads a file opened in binary mode; tables answer as `dict`s, arrays as `list`s, and dates and times as `Date`, `Time` and `DateTime`:

```python
config = Tomllib.loads("""
title = "POOP"
[owner]
name = "Ada"
born = 1815-12-10
[server]
ports = [8000, 8001]
""")
config.at("title").print()
config.at("owner").at("born").class_name().print()
config.at("server").at("ports").print()
Path("app.toml").write_text("debug = true\n")
With(lambda: Path("app.toml").open("rb")).do(lambda f: Tomllib.load(f).print())
Path("app.toml").unlink()
```

```console
$ poop config.py
POOP
Date
8000 8001
{'debug': True}
```

## Operator

Python's `operator` module is `Operator`, in scope with no import. Its functions are blocks, ready for any message that takes one:

```python
[1, 2, 3, 4].reduce(1, Operator.mul).print()
rows = [("ann", 31), ("bob", 20)]
rows.sorted(key=Operator.itemgetter(1)).print()
["b", "A", "c"].sorted(key=Operator.methodcaller("lower")).print()
Operator.neg(5).print()
Operator.contains([1, 2], 2).print()
```

```console
$ poop operators.py
24
('bob', 20) ('ann', 31)
A b c
-5
True
```

## Functools

Python's `functools` module is `Functools`, in scope with no import. Its decorators are written with `@` or called on a block, as Python's are:

```python
Functools.reduce(lambda a, b: a * b, [1, 2, 3, 4]).print()
half = Functools.partial(lambda a, b: a / b, Functools.Placeholder, 2)
half(9).print()
["bb", "c", "aaa"].sorted(
    key=Functools.cmp_to_key(lambda a, b: a.len() - b.len())
).print()
fib = Functools.cache(
    lambda n: (n < 2).if_true_if_false(lambda: n, lambda: fib(n - 1) + fib(n - 2))
)
fib(80).print()
fib.cache_info().hits.print()
```

```console
$ poop functions.py
24
4.5
c bb aaa
23416728348467685
78
```

In a class body, `cached_property` computes an attribute once per instance, and `total_ordering` fills in the comparisons a class lacks:

```python
@Functools.total_ordering
class Box(Object):
    def __init__(self, w, h):
        self.w = w
        self.h = h

    @Functools.cached_property
    def area(self):
        "computing".print()
        return self.w * self.h

    def __lt__(self, other):
        return self.area < other.area

    def __eq__(self, other):
        return self.area == other.area


small = Box(2, 3)
small.area.print()
small.area.print()
(small >= small).print()
```

```console
$ poop shapes.py
computing
6
6
True
```

## Sqlite3

Python's `sqlite3` module is `Sqlite3`, in scope with no import. A database on the disk is a file, opened as `Path` reaches the disk, with no sandbox; `":memory:"` keeps it in memory. Rows come back as POOP values, `With` commits a connection or rolls it back, and a block is a SQL function:

```python
conn = Sqlite3.connect("shop.db")
conn.execute("CREATE TABLE item (name TEXT, price REAL)")
With(lambda: conn).do(
    lambda c: c.executemany(
        "INSERT INTO item VALUES (?, ?)", [("pen", 2.5), ("ink", 7.0)]
    )
)
conn.row_factory = Sqlite3.Row
conn.execute("SELECT * FROM item WHERE price > ?", (3,)).do(
    lambda row: row.at("name").print()
)
conn.create_function("with_tax", 1, lambda price: price * 1.1)
conn.execute("SELECT round(with_tax(sum(price)), 2) FROM item").fetchone().at(0).print()
Try(lambda: conn.execute("SELECT * FROM nope")).except_(
    Sqlite3.OperationalError, lambda e: e.message().print()
).run()
conn.close()
```

```console
$ poop shop.py
ink
10.45
no such table: nope
```

## Html

Python's `html` module is `Html`, in scope with no import. `escape` and `unescape` are messages of the class, since Python's `str` has neither:

```python
Html.escape("<a href='/x?a=1&b=2'>Tom & \"Jerry\"</a>").print()
Html.escape("<i>it's</i>", quote=False).print()
Html.unescape("&lt;p&gt;caf&eacute; &amp; cr&#xE8;me&lt;/p&gt;").print()
```

```console
$ poop page.py
&lt;a href=&#x27;/x?a=1&amp;b=2&#x27;&gt;Tom &amp; &quot;Jerry&quot;&lt;/a&gt;
&lt;i&gt;it's&lt;/i&gt;
<p>café & crème</p>
```

`Html.parser.HTMLParser` reads a page and sends itself a message for each tag, text and comment it finds. A program extends it and overrides the ones it cares about. The page can arrive in pieces, cut anywhere, and `Html.entities` holds the tables of named characters ([ADR 361](adr/0361-html-holds-parser-and-entities.md)):

```python
class Links(Html.parser.HTMLParser):
    def reset(self):
        super().reset()
        self.found = []

    def handle_starttag(self, tag, attrs):
        (tag == "a").if_true(lambda: self.found.append(dict(attrs).get("href")))


page = Links()
page.feed('<p>See <a href="/docs?a=1&amp;b=2">the docs</a> or <a hr')
page.feed('ef="/faq">the FAQ</a>.</p>')
page.close()
page.found.do(lambda link: link.print())
Html.entities.name2codepoint.at("eacute").chr().print()
```

```console
$ poop links.py
/docs?a=1&b=2
/faq
é
```

## Shlex

Python's `shlex` module is `Shlex`, in scope with no import. `split` reads a command line as a shell does, keeping a quoted name whole, and `quote` and `join` write one back:

```python
words = Shlex.split("convert 'my photo.jpg' -resize 50% \"out dir/small.jpg\"")
words.len().print()
words.at(1).print()
Shlex.quote("it's mine").print()
Shlex.join(["rm", "-v", "old notes.txt"]).print()
```

```console
$ poop command.py
5
my photo.jpg
'it'"'"'s mine'
rm -v 'old notes.txt'
```

## Graphlib

Python's `graphlib` module is `Graphlib`, in scope with no import. `TopologicalSorter` and `CycleError` are attributes of it, and a sorter answers its methods as messages:

```python
recipe = Graphlib.TopologicalSorter(
    {"pie": ["dough", "apples"], "dough": ["flour", "butter"]}
)
list(recipe.static_order()).repr().print()

loop = Graphlib.TopologicalSorter({"egg": ["chicken"], "chicken": ["egg"]})
Try(lambda: loop.prepare()).except_(
    Graphlib.CycleError, lambda e: e.message().print()
).run()
```

```console
$ poop recipe.py
['apples', 'flour', 'butter', 'dough', 'pie']
nodes are in a cycle: ['egg', 'chicken', 'egg']
```

## Pprint

Python's `pprint` module is `Pprint`, in scope with no import. It lays a value out over lines, showing each element as `repr` does, and `PrettyPrinter` is a class on it:

```python
config = {
    "name": "poop",
    "deps": ["smalltalk", "python"],
    "limits": {"depth": 6000, "width": 80},
}
Pprint.pprint(config, width=40)
Pprint.pformat([1, 2, 3], width=5).print()
```

```console
$ poop config.py
{'deps': ['smalltalk', 'python'],
 'limits': {'depth': 6000, 'width': 80},
 'name': 'poop'}
[1,
 2,
 3]
```

## HTTPStatus and HTTPMethod

Python's `http` package is in scope as the two enums a program imports from it, `HTTPStatus` and `HTTPMethod`. A status is an `int` and a method a `str`, and what Python reads as an attribute stays one:

```python
status = HTTPStatus(404)
status.name.print()
status.phrase.print()
status.is_client_error.print()
(HTTPStatus.OK == 200).print()
HTTPMethod.POST.description.print()
```

```console
$ poop status.py
NOT_FOUND
Not Found
True
True
Perform target-specific processing with the request payload.
```

## Colorsys

Python's `colorsys` module is `Colorsys`, in scope with no import. Each message converts a colour between RGB and HSV, HLS or YIQ, three numbers in and a `tuple` of three out:

```python
h, s, v = Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)
(h * 360).print()
Colorsys.hsv_to_rgb(h, s, v * 0.5).print()
Colorsys.rgb_to_hls(0, 0, 1).repr().print()
```

```console
$ poop colours.py
30.0
0.5 0.25 0.0
(0.6666666666666666, 0.5, 1.0)
```

## Calendar

Python's `calendar` module is `Calendar`, in scope with no import. Its functions are messages, its constants are attributes, and `Calendar.TextCalendar` makes a calendar object whose `firstweekday` is an attribute, as in Python:

```python
Calendar.isleap(2028).print()
Calendar.weekday(2026, 12, 25).repr().print()
Calendar.month_name.at(Calendar.FEBRUARY).print()
Calendar.monthrange(2026, 2).print()
planner = Calendar.TextCalendar(Calendar.SUNDAY)
planner.prmonth(2026, 2)
```

```console
$ poop planner.py
True
Day.FRIDAY
February
6 28
   February 2026
Su Mo Tu We Th Fr Sa
 1  2  3  4  5  6  7
 8  9 10 11 12 13 14
15 16 17 18 19 20 21
22 23 24 25 26 27 28
```

## Unicodedata

Python's `unicodedata` module is `Unicodedata`, in scope with no import. Its functions read the Unicode database, so text that looks the same can be compared after normalizing it:

```python
cafe = "café"
(cafe == "café").print()
(Unicodedata.normalize("NFC", cafe) == "café").print()
Unicodedata.name("é").print()
Unicodedata.lookup("SNOWMAN").print()
Unicodedata.category("7").print()
Unicodedata.numeric("½").print()
list(Unicodedata.iter_graphemes(cafe)).len().print()
```

```console
$ poop accents.py
False
True
LATIN SMALL LETTER E WITH ACUTE
☃
Nd
0.5
4
```

## Difflib

Python's `difflib` module is `Difflib`, in scope with no import. It finds the word a user meant, lays out what changed between two lists of lines, and measures how alike two sequences are:

```python
Difflib.get_close_matches("appel", ["ape", "apple", "peach"]).print()
old = ["one\n", "two\n", "three\n"]
new = ["one\n", "too\n", "three\n"]
Difflib.unified_diff(old, new, "old.txt", "new.txt").do(lambda line: line.print(end=""))
sm = Difflib.SequenceMatcher(None, "abcd", "bcde")
sm.ratio().print()
match = sm.find_longest_match()
match.repr().print()
(match.a, match.size).print()
```

```console
$ poop changes.py
apple ape
--- old.txt
+++ new.txt
@@ -1,3 +1,3 @@
 one
-two
+too
 three
0.75
Match(a=1, b=0, size=3)
1 3
```

## Urllib

Python's `urllib` package is `Urllib`, in scope with no import, and its `parse` module is the attribute `Urllib.parse`, as `urllib.parse` reads in Python. It splits, joins, quotes and builds URLs without touching the network; a parsed URL is a named tuple whose fields, `hostname` and `port` are attributes:

```python
url = Urllib.parse.urlparse("https://ana@example.com:8080/search?q=poop&page=2#top")
url.hostname.print()
url.port.print()
Urllib.parse.parse_qs(url.query).print()
url.replace(fragment="").geturl().print()
Urllib.parse.urlencode({"q": "smalltalk python", "page": 3}).print()
Urllib.parse.quote("café com leite").print()
Urllib.parse.urljoin("https://example.com/docs/a.html", "b.html").print()
```

```console
$ poop urls.py
example.com
8080
{'q': ['poop'], 'page': ['2']}
https://ana@example.com:8080/search?q=poop&page=2
q=smalltalk+python&page=3
caf%C3%A9%20com%20leite
https://example.com/docs/b.html
```

### Over the network

`Urllib.request`, `Urllib.error` and `Urllib.robotparser` reach the network as Python's modules do, with no sandbox. `urlopen` answers a response that reads `bytes` and that `With` closes; a failed request raises `Urllib.error.HTTPError` or `Urllib.error.URLError`, which a handler reads as a response too (`e.code`, `e.reason`, `e.read()`). The snippet opens a `data:` URL, which needs no connection; an `https://` URL opens the same way:

```python
With(lambda: Urllib.request.urlopen("data:text/plain;charset=utf-8,hello%20POOP")).do(
    lambda r: (
        r.headers.get_content_type().print(),
        r.read().decode().print(),
    )
)
Urllib.request.Request(
    "https://example.com/api", data=b"{}", method="PUT"
).get_method().print()
rules = Urllib.robotparser.RobotFileParser()
rules.parse(["User-agent: *", "Disallow: /private"])
rules.can_fetch("poop", "https://example.com/private/a").print()
```

```console
$ poop fetch.py
text/plain
hello POOP
PUT
False
```

An opener asks its handlers, in turn, to change a request, open it and look at the response. `build_opener` makes one of Python's own handlers and of those it is given: `HTTPCookieProcessor` keeps the cookies in an [`Http.cookiejar`](#http) jar, `HTTPBasicAuthHandler` answers a server that asks for a password, and `ProxyHandler` names a proxy. A program extends `BaseHandler`, and is asked by the name of its messages: `kitchen_open` opens `kitchen:`, and `http_error_404` answers a page that is missing ([ADR 364](adr/0364-urllib-request-holds-openers-a-program-extends.md)):

```python
class Kitchen(Urllib.request.BaseHandler):
    def kitchen_open(self, request):
        return Io.BytesIO("a pot of {}".format(request.selector).encode())


Urllib.request.build_opener(Kitchen).open("kitchen:tea").read().print()
```

```text
b'a pot of tea'
```

## Struct

Python's `struct` module is `Struct`, in scope with no import. `Struct(">IH")` compiles a format, whose `pack` answers a `bytes` and whose `unpack` answers a `tuple`; the class answers the module's functions under the same names, with the format first:

```python
header = Struct(">IH")
data = header.pack(1, 2)
data.print()
header.unpack(data).repr().print()
header.size.print()
Struct.unpack("<h", b"\xff\xff").repr().print()
Struct.calcsize("<qd").print()
```

```console
$ poop records.py
b'\x00\x00\x00\x01\x00\x02'
(1, 2)
6
(-1,)
16
```

## Array

Python's `array` module is `Array`, in scope with no import. `Array("i", [1, 2, 3])` holds machine values of one type, named by its type code, and answers every collection message a `list` answers; its bytes are POOP's `bytes`:

```python
samples = Array("h", [3, 1, 2])
samples.append(4)
samples.print()
samples.sum().print()
samples.sorted().repr().print()
samples.tobytes().len().print()
Array("d", [0.5, 1.5]).at(1).print()
```

```console
$ poop samples.py
array('h', [3, 1, 2, 4])
10
[1, 2, 3, 4]
8
1.5
```

## Http

Python's `http` package is also in scope whole, as `Http`, beside the two enums: `Http.client` holds its connections and `Http.cookies` its cookie jars, as `http.client` and `http.cookies` read in Python, and `Http.HTTPStatus` is `HTTPStatus`. A connection reaches the network as Python's does, with no sandbox, and answers the `HTTPResponse` `urlopen` answers; a cookie jar maps names to morsels with `at` and `at_put`:

```python
jar = Http.cookies.SimpleCookie('theme=dark; session="abc 123"')
jar.at("session").value.print()
jar.at("session").at_put("path", "/")
jar.at("session").at_put("httponly", True)
jar.at("session").output().print()
conn = Http.client.HTTPConnection("example.com", timeout=5)
conn.port.print()
Http.client.responses.at(404).print()
Http.HTTPStatus.CREATED.phrase.print()
```

```console
$ poop cookies.py
abc 123
Set-Cookie: session="abc 123"; HttpOnly; Path=/
80
Not Found
Created
```

A request is `conn.request("GET", "/")`, then `conn.getresponse().read()`; a failure raises the mirror of `http.client`'s class, such as `Http.client.RemoteDisconnected`.

`Http.cookiejar` keeps the cookies of a site from one request to the next. A jar is a collection of cookies, and an opener of `Urllib.request` fills it and sends back what its policy allows. `LWPCookieJar` and `MozillaCookieJar` also `save` and `load` a file ([ADR 365](adr/0365-http-holds-cookiejar.md)):

```python
class Page(Http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Set-Cookie", "theme=dark")
        self.end_headers()
        self.wfile.write(self.headers.get("Cookie", "no cookie").encode())

    def log_message(self, *args):
        pass


server = Http.server.HTTPServer(("127.0.0.1", 0), Page)
Threading.Thread(target=lambda: server.serve_forever(), daemon=True).start()
url = "http://127.0.0.1:{}/".format(server.server_address.at(1))

jar = Http.cookiejar.CookieJar()
opener = Urllib.request.build_opener(Urllib.request.HTTPCookieProcessor(jar))
opener.addheaders = [("User-agent", "poop")]
opener.open(url).read().print()
opener.open(url).read().print()
jar.do(lambda cookie: cookie.print())
```

```text
b'no cookie'
b'theme=dark'
<Cookie theme=dark for 127.0.0.1/>
```

### Serving requests

`Http.server` serves them. A program subclasses `BaseHTTPRequestHandler` and answers `do_GET`, `do_POST` and the rest, as in Python; the server builds an instance of the class for each request. `serve_forever` serves until `shutdown` is sent from another thread, and `handle_request` serves one, which lets a program answer its own request:

```python
class Hello(Http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = ("hello from " + self.path).encode()
        self.send_response(200)
        self.send_header("Content-Length", body.len())
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        args.at(1).print()


server = Http.server.HTTPServer(("127.0.0.1", 0), Hello)
conn = Http.client.HTTPConnection("127.0.0.1", server.server_port)
conn.request("GET", "/poop")
server.handle_request()
conn.getresponse().read().decode().print()
server.server_close()
```

```console
$ poop serve.py
200
hello from /poop
```

Python's `log_message` writes each request to standard error; `Hello` overrides it to print the status. An override can fill the `%` template it is sent, `(fmt % args).print()`, as Python's does.

`Http.server.HTTPSServer` and `ThreadingHTTPSServer` serve over TLS, presenting the certificate in `certfile`: `Http.server.HTTPSServer(("127.0.0.1", 8443), Hello, certfile="cert.pem", keyfile="key.pem")`.

## Cmath

Python's `cmath` module is `Cmath`, in scope with no import. Its functions take any number, a `complex` among them, and answer a `complex` where `Math` would refuse:

```python
Cmath.sqrt(-4).print()
r, phi = Cmath.polar(1j)
phi.print()
Cmath.rect(2, 0).print()
Cmath.isclose(Cmath.exp(1j * Cmath.pi), -1, abs_tol=1e-9).print()
```

```console
$ poop roots.py
2j
1.5707963267948966
(2+0j)
True
```

## Copy

Python's `copy` module is `Copy`, in scope with no import. `copy` answers a new object with the items the original holds, `deepcopy` one that copies it too, and `replace` a copy of a dataclass, a named tuple or a date with some fields changed:

```python
board = [["x", "o"], ["o", "x"]]
shallow = Copy.copy(board)
deep = Copy.deepcopy(board)
board.at(0).append("x")
shallow.at(0).len().print()
deep.at(0).len().print()
Copy.replace(Date(2026, 12, 8), year=2027).print()
```

```console
$ poop board.py
3
2
2027-12-08
```

## Binascii

Python's `binascii` module is `Binascii`, in scope with no import. It turns bytes into hexadecimal, base 64, base 32, base 85, uuencode or quoted-printable text and back, and answers the CRC checksums:

```python
digest = Hashlib.sha256(b"poop").digest()
Binascii.hexlify(digest.slice(0, 4), ":").print()
Binascii.unhexlify("706f6f70").print()
Binascii.b2a_base64(b"poop", newline=False).print()
Binascii.crc32(b"poop").print()
```

```console
$ poop hex.py
b'12:e9:0b:8e'
b'poop'
b'cG9vcA=='
3146839497
```

## Mimetypes

Python's `mimetypes` module is `Mimetypes`, in scope with no import. It guesses a file's type from its name, and the extension for a type:

```python
Mimetypes.guess_type("report.tar.gz").repr().print()
Mimetypes.guess_file_type(Path("photo.jpg")).repr().print()
Mimetypes.guess_extension("text/html").print()
Mimetypes.add_type("text/x-poop", ".poop")
Mimetypes.guess_type("main.poop").repr().print()
```

```console
$ poop types.py
('application/x-tar', 'gzip')
('image/jpeg', None)
.html
('text/x-poop', None)
```

## Bz2

Python's `bz2` module is `Bz2`, in scope with no import. `compress` and `decompress` work on bytes in memory, `open` answers a `File` that reads and writes a `.bz2` file as any other, and `BZ2Compressor` takes its data one piece at a time:

```python
packed = Bz2.compress(b"poop " * 100)
packed.len().print()
Bz2.decompress(packed).len().print()
With(lambda: Bz2.open(Path("notes.txt.bz2"), "wt")).do(lambda f: f.write("one\ntwo\n"))
With(lambda: Bz2.open(Path("notes.txt.bz2"), "rt")).do(
    lambda f: f.read().split().print()
)
```

```console
$ poop pack.py
47
500
one two
```

## Lzma

Python's `lzma` module is `Lzma`, in scope with no import. It reads and writes `.xz` files and LZMA streams as `Bz2` does `.bz2` ones, with the presets, checks and filter chains `lzma` takes:

```python
packed = Lzma.compress(b"poop " * 100, preset=9 | Lzma.PRESET_EXTREME)
packed.slice(0, 6).print()
Lzma.decompress(packed).len().print()
d = Lzma.LZMADecompressor()
d.decompress(Lzma.compress(b"hi", check=Lzma.CHECK_SHA256)).print()
d.check.print()
```

```console
$ poop pack.py
b'\xfd7zXZ\x00'
500
b'hi'
10
```

## Tempfile

Python's `tempfile` module is `Tempfile`, in scope with no import. A temporary file is a `File` that is removed when it is closed, and a temporary directory is removed, with all it holds, when the `With` body that uses it ends:

```python
With(lambda: Tempfile.TemporaryFile("w+")).do(
    lambda f: [f.write("draft"), f.seek(0), f.read().print()]
)
With(lambda: Tempfile.TemporaryDirectory(prefix="poop-")).do(
    lambda name: Path(name).joinpath("a.txt").write_text("hi").print()
)
Tempfile.gettempdir().print()
```

```console
$ poop scratch.py
draft
2
/tmp
```

## Shutil

Python's `shutil` module is `Shutil`, in scope with no import. It copies, moves and removes files and whole trees, packs and unpacks archives, and finds a program on the `PATH`:

```python
Path("site/css").mkdir(parents=True, exist_ok=True)
Path("site/css/a.css").write_text("body {}")
Path("site/css/a.css.map").write_text("{}")
Shutil.copytree(
    "site", "backup", ignore=Shutil.ignore_patterns("*.map"), dirs_exist_ok=True
).print()
Glob.glob("backup/**/*", recursive=True).sorted().print()
Shutil.make_archive("site", "zip", "site").endswith("site.zip").print()
Shutil.rmtree("backup")
Shutil.which("sh").print()
```

```console
$ poop backup.py
backup
backup/css backup/css/a.css
True
/usr/bin/sh
```

## Zipfile

Python's `zipfile` module is `Zipfile`, in scope with no import. `Zipfile.ZipFile` opens an archive to read, write or append to, and `With` closes it; a member read as a stream is a `File`:

```python
Path("notes.txt").write_text("one\ntwo\n")
With(lambda: Zipfile.ZipFile("notes.zip", "w", Zipfile.ZIP_DEFLATED)).do(
    lambda z: [z.write("notes.txt"), z.writestr("readme.txt", "hello")]
)
z = Zipfile.ZipFile("notes.zip")
z.namelist().print()
z.read("readme.txt").print()
z.getinfo("notes.txt").file_size.print()
With(lambda: z.open("notes.txt")).do(lambda f: f.do(lambda line: line.strip().print()))
z.extractall("unpacked")
```

```console
$ poop pack.py
notes.txt readme.txt
b'hello'
8
b'one'
b'two'
```

`Zipfile.Path` reads an archive as `Path` reads the disk ([ADR 346](adr/0346-zipfile-holds-path.md)):

```python
With(lambda: Zipfile.ZipFile("site.zip", "w")).do(
    lambda z: [z.writestr("index.md", "home"), z.writestr("docs/a.md", "first")]
)
site = Zipfile.Path("site.zip")
site.iterdir().do(lambda entry: (entry.name, entry.is_dir()).print())
(site / "docs" / "a.md").read_text().print()
list(site.glob("**/*.md")).print()
```

```console
$ poop site.py
index.md False
docs True
first
site.zip/docs/a.md
```

## Tarfile

Python's `tarfile` module is `Tarfile`, in scope with no import. `Tarfile.open` reads or writes an archive, compressed with gzip, bzip2, xz or zstd as its mode says, and `With` closes it; a member read as a stream is a `File`, and its record is a `TarInfo`:

```python
Path("site").mkdir()
Path("site/index.html").write_text("<p>hi</p>\n")
With(lambda: Tarfile.open("site.tar.gz", "w:gz")).do(lambda t: t.add("site"))
t = Tarfile.open("site.tar.gz")
t.getnames().repr().print()
t.getmember("site/index.html").size.print()
With(lambda: t.extractfile("site/index.html")).do(lambda f: f.read().print())
t.extractall("unpacked", filter="data")
Path("unpacked/site/index.html").read_text().strip().print()
```

```console
$ poop pack.py
['site', 'site/index.html']
10
b'<p>hi</p>\n'
<p>hi</p>
```

## Configparser

Python's `configparser` module is `Configparser`, in scope with no import. A `ConfigParser` reads `.ini` text from a string, a `Dict`, a `File` or files named by a `str` or a `Path`; a section is a mapping read with `at`, and `%(name)s` is interpolated as Python's is:

```python
Path("app.ini").write_text(
    "[DEFAULT]\nhost = localhost\n\n[db]\nport = 5432\nurl = %(host)s:%(port)s\n"
)
config = Configparser.ConfigParser()
config.read("app.ini")
config.sections().repr().print()
config.at("db").at("url").print()
config.getint("db", "port").print()
config.get("db", "user", fallback="poop").print()
config.set("db", "port", "6543")
With(lambda: Path("app.ini").open("w")).do(lambda f: config.write(f))
```

```console
$ poop settings.py
['db']
localhost:5432
5432
poop
```

## Contextlib

Python's `contextlib` module is `Contextlib`, in scope with no import. Its managers are entered with `With`: `suppress` drops the failures it names, `chdir` moves the working directory for the body, `redirect_stdout` sends what the body prints to a `File`, and an `ExitStack` unwinds managers and blocks together, last in first out:

```python
With(lambda: Contextlib.suppress(KeyError)).do(lambda _: {}.at("missing"))
Path("logs").mkdir()
With(lambda: Contextlib.chdir("logs")).do(lambda _: Path.cwd().name.print())
With(lambda: Path("out.txt").open("w")).do(
    lambda out: With(lambda: Contextlib.redirect_stdout(out)).do(
        lambda _: "captured".print()
    )
)
Path("out.txt").read_text().strip().print()
With(lambda: Contextlib.ExitStack()).do(
    lambda stack: [
        stack.callback(lambda: "cleaned up".print()),
        stack.enter_context(Path("a.txt").open("w")).write("hi"),
        "working".print(),
    ]
)
```

```console
$ poop tidy.py
logs
captured
working
cleaned up
```

An `AsyncExitStack` does the same for asynchronous managers, entered with `AsyncWith`. `enter_async_context` and `aclose` answer a coroutine, and `push_async_callback` takes an async method:

```python
class Job(object):
    async def release(self, name):
        ("released " + name).print()

    async def work(self, stack):
        stack.push_async_callback(self.release, "db")
        stack.enter_async_context(self.lock).await_()
        self.lock.locked().print()

    async def main(self):
        self.lock = Async.Lock()
        AsyncWith(lambda: Contextlib.AsyncExitStack()).do(
            lambda s: self.work(s)
        ).await_()
        self.lock.locked().print()


Async.run(Job().main())
```

```console
$ poop job.py
True
released db
False
```

`contextmanager` turns a method or block that yields once into a manager, as Python's does ([ADR 265](adr/0265-contextlib-contextmanager-turns-a-generator-into-a-manager.md)):

```python
class Tag:
    def __init__(self, name):
        self.name = name

    @Contextlib.contextmanager
    def opened(self):
        f"<{self.name}>".print()
        yield self.name
        f"</{self.name}>".print()


With(lambda: Tag("b").opened()).do(lambda name: name.upper().print())
```

```console
$ poop tag.py
<b>
B
</b>
```

`asynccontextmanager` turns an async method that yields once into a manager that `AsyncWith` enters, and `aclosing(thing)` awaits `thing.aclose()` when the body ends ([ADR 268](adr/0268-contextlib-asynccontextmanager-and-aclosing-are-entered-with-asyncwith.md)):

```python
class Conn:
    def __init__(self, name):
        self.name = name

    @Contextlib.asynccontextmanager
    async def opened(self):
        f"open {self.name}".print()
        yield self.name.upper()
        f"close {self.name}".print()


class Main:
    async def main(self):
        AsyncWith(lambda: Conn("db").opened()).do(lambda name: self.use(name)).await_()

    async def use(self, name):
        f"using {name}".print()


Async.run(Main().main())
```

```console
$ poop conn.py
open db
using DB
close db
```

`ContextDecorator` is not mirrored.

## Io

Python's `io` module is `Io`, in scope with no import. A `StringIO` holds text in memory and a `BytesIO` holds bytes; each is a `File`, so whatever takes a file takes one, and `getvalue` answers what was written:

```python
out = Io.StringIO()
Csv.writer(out).writerow(["name", "age"])
With(lambda: Contextlib.redirect_stdout(out)).do(lambda _: "done".print())
out.getvalue().repr().print()
data = Io.BytesIO("olá\n".encode("utf-8"))
Io.TextIOWrapper(data, encoding="utf-8").readline().repr().print()
```

```console
$ poop buffers.py
'name,age\r\ndone\n'
'olá\n'
```

## Filecmp

Python's `filecmp` module is `Filecmp`, in scope with no import. `cmp` compares two files, `cmpfiles` a list of names in two directories, and a `dircmp` compares two directories, its findings read as attributes:

```python
Path("old").mkdir(exist_ok=True)
Path("new").mkdir(exist_ok=True)
Path("old/a.txt").write_text("same")
Path("new/a.txt").write_text("same")
Path("old/b.txt").write_text("before")
Path("new/b.txt").write_text("after, longer")
Filecmp.cmp("old/a.txt", "new/a.txt").print()
Filecmp.cmpfiles("old", "new", ["a.txt", "b.txt"]).repr().print()
Filecmp.dircmp("old", "new").diff_files.repr().print()
```

```console
$ poop compare.py
True
(['a.txt'], ['b.txt'], [])
['b.txt']
```

## Quopri

Python's `quopri` module is `Quopri`, in scope with no import. It encodes bytes as quoted-printable, the encoding of mail bodies that are mostly ASCII, and decodes them back; `encode` and `decode` read one `File` opened as bytes and write another:

```python
encoded = Quopri.encodestring("Olá, mundo".encode("utf-8"))
encoded.print()
Quopri.decodestring(encoded).decode("utf-8").print()
out = Io.BytesIO()
Quopri.encode(Io.BytesIO(b"tab\there"), out, True)
out.getvalue().print()
```

```console
$ poop mail.py
b'Ol=C3=A1, mundo'
Olá, mundo
b'tab=09here'
```

## Reprlib

Python's `reprlib` module is `Reprlib`, in scope with no import. `repr` answers a value's text cut down to a readable size, as a log line needs; a `Repr` sets the limits, each an attribute:

```python
Reprlib.repr(list(range(1000))).print()
Reprlib.repr("word " * 40).print()
short = Reprlib.Repr(maxlist=3, fillvalue="…")
short.repr([1, 2, 3, 4, 5]).print()
short.maxlist = 4
short.repr([1, 2, 3, 4, 5]).print()
```

```console
$ poop short.py
[0, 1, 2, 3, 4, 5, ...]
'word word wo...rd word word '
[1, 2, 3, …]
[1, 2, 3, 4, …]
```

A class whose `repr` walks what it holds sends that walk through `Reprlib.recursive_repr()`, which answers `...` where the object comes round again: `shown = Reprlib.recursive_repr()(lambda self: ...)`, and `def repr(self): return self.shown()`.

## Plistlib

Python's `plistlib` module is `Plistlib`, in scope with no import. It reads and writes the property lists macOS and iOS keep settings in, XML or binary, as POOP's own values: a `Dict`, a `list`, a `str`, an `int`, a `float`, a `bool`, a `bytes` and a `DateTime`:

```python
data = Plistlib.dumps({"name": "poop", "version": 2, "tags": ["a", "b"]})
data.decode("utf-8").splitlines().at(4).strip().print()
Plistlib.loads(data).at("tags").print()
binary = Plistlib.dumps({"ok": True}, fmt=Plistlib.FMT_BINARY)
Plistlib.loads(binary).at("ok").print()
```

```console
$ poop settings.py
<key>name</key>
a b
True
```

## Dbm

Python's `dbm` module is `Dbm`, in scope with no import. `open` answers a database on disk, a mapping of `bytes` to `bytes` read and written with `Dict`'s spelling; a `str` is stored as its UTF-8 bytes:

```python
With(lambda: Dbm.open("cache", "c")).do(
    lambda db: [
        db.at_put("page", "<p>hi</p>"),
        db.at_put("hits", "1"),
    ]
)
db = Dbm.open("cache")
db.at("page").decode("utf-8").print()
db.includes("hits").print()
db.get("missing", b"none").print()
db.close()
```

```console
$ poop cache.py
<p>hi</p>
True
b'none'
```

## Locale

Python's `locale` module is `Locale`, in scope with no import. `setlocale` chooses the conventions numbers, money and sorting follow, for the whole program as in Python, and the other messages read them:

```python
Locale.setlocale(Locale.LC_ALL, "C").print()
Locale.localeconv().at("decimal_point").print()
Locale.format_string("%.2f", 1234.5, grouping=True).print()
Locale.atof("3.25").print()
["b", "a", "c"].sorted(key=Locale.strxfrm).print()
```

```console
$ poop numbers.py
C
.
1234.50
3.25
a b c
```

## Gettext

Python's `gettext` module is `Gettext`, in scope with no import. `translation` reads a program's messages in the reader's language from the `.mo` catalogs under a folder, `locale/pt_BR/LC_MESSAGES/app.mo` for Brazilian Portuguese; with `fallback=True` and no catalog found, every message comes back as written:

```python
t = Gettext.translation("app", "locale", ["pt_BR"], fallback=True)
t.gettext("Hello").print()
[1, 2].do(lambda n: t.ngettext("{} file", "{} files", n).format(n).print())
t.class_name().print()
```

```console
$ poop hello.py
Hello
1 file
2 files
NullTranslations
```

With a catalog at `locale/pt_BR/LC_MESSAGES/app.mo` that translates these messages, `t` is a `GNUTranslations` and the same lines print its Portuguese.

## Codecs

Python's `codecs` module is `Codecs`, in scope with no import, over every codec Python has, `rot13` and `base64` as well as the text encodings. Besides `encode` and `decode`, it decodes bytes that arrive in pieces, holding a character split between two of them, and names the byte-order marks:

```python
Codecs.encode("olá", "latin-1").print()
decoder = Codecs.getincrementaldecoder("utf-8")()
list([b"ol", b"\xc3", b"\xa1"].map(lambda piece: decoder.decode(piece))).repr().print()
Codecs.iterdecode([b"\xc3", b"\xa9!"], "utf-8").repr().print()
Codecs.BOM_UTF8.print()
```

```console
$ poop pieces.py
b'ol\xe1'
['ol', '', 'á']
['é!']
b'\xef\xbb\xbf'
```

A program builds its own codec as a `CodecInfo` over two blocks, each answering `(result, length consumed)`, and registers a block that finds it by name. From then on `str.encode`, `bytes.decode`, `Codecs` and `Path.open` take it, as Python's take a registered codec:

```python
class Shout:
    def search(self, name):
        return (name == "shout").if_true_if_false(
            lambda: Codecs.CodecInfo(
                lambda text, errors="strict": (text.upper().encode(), text.len()),
                lambda data, errors="strict": (data.decode().lower(), data.len()),
                name="shout",
            ),
            lambda: None,
        )


search = Shout().search
Codecs.register(search)
"hello".encode("shout").print()
b"HELLO".decode("shout").print()
Codecs.unregister(search)
```

```console
$ poop shout.py
b'HELLO'
hello
```

An error handler is a block over the failure, which reads `start`, `end` and `object` as an `except_` handler does, and answers the replacement and where to go on. Once registered, every `encode` and `decode` that names it uses it:

```python
Codecs.register_error("mark", lambda e: ("<{}>".format(e.end), e.end))
"aé".encode("ascii", "mark").print()
Try(lambda: "é".encode("ascii")).except_(
    UnicodeEncodeError, lambda e: Codecs.xmlcharrefreplace_errors(e).repr().print()
).run()
```

```console
$ poop mark.py
b'a<2>'
('&#233;', 1)
```

## Pickle

Python's `pickle` module is `Pickle`, in scope with no import. `dumps` writes POOP's values, the program's own classes and their instances. `loads` finds every global the data names as Python's `pickle` finds it, so data from elsewhere runs what it calls, as it does in Python. Data that names a global other than the natives POOP's values are written as is read in a Python process of its own, which shares the program's output and directory, so what it calls never reaches the interpreter that runs the program. What it rebuilds comes back as POOP values, and the program's classes are handed nothing else: a value no POOP type twins, such as a Python function, is refused when it reaches the program. A program class is written by its name, as Python writes a class of the script that runs, and found again in the program that loads it, POOP's or Python's ([ADR 244](adr/0244-pickle-names-a-program-class-as-python-does.md)):

```python
class Point(object):
    def __init__(self, x, y):
        self.x = x
        self.y = y


data = Pickle.dumps([Point(1, 2), {"tags": ("a", "b")}])
saved = Pickle.loads(data)
saved.at(0).x.print()
saved.at(1).print()
Try(lambda: Pickle.loads(b"cbuiltins\nprint\n.")).except_(
    Pickle.UnpicklingError, lambda e: e.message().print()
).run()
```

```console
$ poop points.py
1
{'tags': ('a', 'b')}
cannot load a builtin_function_or_method — only POOP's values and the program's own classes are loaded
```

A program restricts what a pickle may load as a Python program does, with a subclass of `Pickle.Unpickler` that overrides `find_class`. The override is asked about every global the data names before any of them runs, and lets one through by answering what `super().find_class(module, name)` answers ([ADR 241](adr/0241-pickle-asks-a-program-s-find-class.md)):

```python
class Safe(Pickle.Unpickler):
    def find_class(self, module, name):
        Pickle.UnpicklingError.raise_("forbidden: " + module + "." + name)


data = b"cos\nsystem\n(S'echo hi'\ntR."
Try(lambda: Safe(Io.BytesIO(data)).load()).except_(
    Pickle.UnpicklingError, lambda e: e.message().print()
).run()
```

```console
$ poop safe.py
forbidden: os.system
```

`persistent_id` and `persistent_load` reach a program's overrides too. `reducer_override` and `dispatch_table` have no POOP form.

A member of the program's enum and a named tuple are written by their class's name too, and come back as the running program's member and class ([ADR 242](adr/0242-pickle-writes-enum-members-and-named-tuples.md)).

## Shelve

Python's `shelve` module is `Shelve`, in scope with no import: a dictionary kept on disk, whose values are written and read by `Pickle`. It keeps what `Pickle` writes, POOP's values and the program's own classes and their instances, and reads what `Pickle` reads, refusing a value no POOP type twins. A shelf is read and written with `Dict`'s spelling, and `writeback=True` writes back a value changed in place when the shelf closes:

```python
class Task(object):
    def __init__(self, title):
        self.title = title
        self.done = False


With(lambda: Shelve.open("todo")).do(lambda db: db.at_put("t1", Task("write the ADR")))

db = Shelve.open("todo", writeback=True)
db.at("t1").done = True
db.close()

db = Shelve.open("todo", "r")
db.at("t1").title.print()
db.at("t1").done.print()
db.keys().print()
db.close()
```

```console
$ poop todo.py
write the ADR
True
t1
```

## Poplib

Python's `poplib` module is `Poplib`, in scope with no import. A `POP3` session connects as it is built, and every POP3 command is a message under Python's name, `pass_` included. The server's replies are `bytes`, as in Python:

```python
pop = Poplib.POP3("mail.example.com")
pop.user("ana")
pop.pass_("secret")
count, size = pop.stat()
count.print()
response, lines, octets = pop.retr(1)
lines.at(0).decode("utf-8").print()
pop.quit()
```

```console
$ poop inbox.py
2
Subject: hi
```

`POP3_SSL` and `stls` speak TLS with the `Ssl` context passed as `context`. Given none, they use `poplib`'s own default, as Python's do, which checks no certificate.

## Smtplib

Python's `smtplib` module is `Smtplib`, in scope with no import. An `SMTP` session sends what `Email` builds, and every SMTP command is a message under Python's name. `With` sends `QUIT` when the body ends:

```python
msg = Email.message.EmailMessage()
msg.at_put("From", "ana@example.com")
msg.at_put("To", "bo@example.com")
msg.at_put("Subject", "hi")
msg.set_content("hello")

With(lambda: Smtplib.SMTP("mail.example.com")).do(
    lambda smtp: [smtp.login("ana", "secret"), smtp.send_message(msg)]
).at(1).print()
```

```console
$ poop send.py
{}
```

A refusal is raised as the mirror of its class, with its fields as attributes: `Smtplib.SMTPAuthenticationError`'s `smtp_code` is the server's code. `SMTP_SSL` and `starttls` speak TLS with the `Ssl` context passed as `context`; given none, they use `smtplib`'s own default, which checks no certificate.

## Imaplib

Python's `imaplib` module is `Imaplib`, in scope with no import. An `IMAP4` session connects as it is built, every IMAP command is a message under Python's name, and each answers Python's `(typ, data)` tuple. `With` logs out when the body ends:

```python
class Inbox(object):
    def read(self, imap):
        imap.login("ana", "secret")
        imap.select("INBOX")
        typ, data = imap.search(None, "ALL")
        data.at(0).split().len().print()
        typ, data = imap.fetch("1", "(RFC822)")
        return data.at(0).at(1)


With(lambda: Imaplib.IMAP4("mail.example.com")).do(
    lambda imap: Inbox().read(imap)
).print()
```

```console
$ poop inbox.py
2
b'hello world'
```

`IMAP4_SSL` and `starttls` speak TLS with the `Ssl` context passed as `ssl_context`; given none, they use `imaplib`'s own default, which checks no certificate. `IMAP4_stream(command)` speaks IMAP to a command the shell runs, over its standard input and output, as Python's does ([ADR 225](adr/0225-imaplib-speaks-to-a-command-through-imap4-stream.md)).

## Ftplib

Python's `ftplib` module is `Ftplib`, in scope with no import. An `FTP` session answers every FTP command under Python's name. A transfer sends each line or block to a block, and stores what a `File` opened as binary holds:

```python
ftp = Ftplib.FTP("ftp.example.com", "ana", "secret")
ftp.nlst().print()
ftp.retrlines("RETR a.txt", lambda line: line.upper().print())
ftp.storbinary("STOR up.bin", Io.BytesIO(b"abc"))
ftp.quit()
```

```console
$ poop transfer.py
a.txt b.bin
ONE
TWO
```

`Ftplib.all_errors` is the tuple of classes Python's is, so `Try(...).except_(Ftplib.all_errors, ...)` catches every failure of a session. `FTP_TLS` speaks TLS with the `Ssl` context passed as `context`; given none, it uses `ftplib`'s own default, which checks no certificate, and the methods that hand out a socket have no POOP form.

## Socketserver

Python's `socketserver` module is `Socketserver`, in scope with no import. A program serves a protocol of its own as a Python program does: it subclasses a handler, answers `handle`, and hands the class to a server. A stream handler reads `rfile` and writes `wfile`:

```python
class Echo(Socketserver.StreamRequestHandler):
    def handle(self):
        self.wfile.write(self.rfile.readline().upper())


class Server(Socketserver.TCPServer):
    allow_reuse_address = True


With(lambda: Server(("127.0.0.1", 9000), Echo)).do(
    lambda server: server.serve_forever()
)
```

```console
$ poop echo.py &
$ echo hello | nc -q1 127.0.0.1 9000
HELLO
```

A `BaseRequestHandler` reads its connection as `self.request`, a `socket` that answers `recv`, `sendall` and their siblings; a datagram handler's `request` is the data and the socket. The Unix servers take a path. The forking servers, and a program's server that puts `Socketserver.ForkingMixIn` before a server class, handle each request in a child process, as Python's do ([ADR 224](adr/0224-socketserver-forks-a-child-per-request.md)). `ThreadingMixIn` has no POOP form: the threading servers are mirrored already composed.

A program's server class overrides the hooks Python's server calls on itself, `verify_request`, `process_request`, `handle_error`, `handle_timeout`, `service_actions` and the rest, and `super()` reaches Python's ([ADR 240](adr/0240-a-server-s-hooks-reach-the-program-s-overrides.md)). A hook reads a request and a client address as a handler does:

```python
class Local(Socketserver.TCPServer):
    def verify_request(self, request, client_address):
        return client_address.at(0) == "127.0.0.1"

    def handle_error(self, request, client_address):
        ("failed for " + client_address.at(0)).print()
```

A server serves on a `Threading.Thread` while the program goes on, and `shutdown`, sent from another thread, waits until that `serve_forever` has stopped, as in Python:

```python
server = Socketserver.ThreadingTCPServer(("127.0.0.1", 9000), Echo)
loop = Threading.Thread(target=lambda: server.serve_forever())
loop.start()
Time.sleep(60)
server.shutdown()
server.server_close()
```

## Socket

Python's `socket` module is `Socket`, in scope with no import. A program opens a connection, serves one or sends a datagram as a Python program does; every function and constant of Python's module is a message or a constant of `Socket`, and a socket answers every message Python's does ([ADR 255](adr/0255-socket-mirrors-python-s-socket-module.md)):

```python
srv = Socket.create_server(("127.0.0.1", 0))
port = srv.getsockname().at(1)
cli = Socket.create_connection(("127.0.0.1", port))
conn = srv.accept().at(0)
cli.sendall(b"ping")
conn.recv(16).print()
conn.family.repr().print()
With(lambda: conn).do(lambda c: c.sendall(b"pong"))
cli.recv(16).print()
```

```console
$ poop ping.py
b'ping'
AddressFamily.AF_INET
b'pong'
```

`Socket.socket(Socket.AF_INET, Socket.SOCK_DGRAM)` builds one as Python's `socket.socket` does, and `With` closes it. `makefile` answers a `File`, `recv_into` fills a `bytearray`, and a timeout is raised as `TimeoutError`, which `Socket.timeout` names, as in Python. A name that does not resolve is raised as `Socket.gaierror`.

## Select

Python's `select` module is `Select`, in scope with no import. `Select.select` waits until one of a program's sockets, files or descriptors is ready, and answers the program's own objects, as Python's does; `Select.poll()` and `Select.epoll()` register descriptors and poll them ([ADR 256](adr/0256-select-mirrors-python-s-select-module.md)):

```python
pair = Socket.socketpair()
a = pair.at(0)
pair.at(1).sendall(b"x")
ready = Select.select([a], [], [], 1.0)
ready.at(0).at(0).is_identical(a).print()
p = Select.poll()
p.register(a, Select.POLLIN)
p.poll(0).len().print()
```

```console
$ poop wait.py
True
1
```

## Selectors

Python's `selectors` module is `Selectors`, in scope with no import. A selector watches a program's sockets and files, and answers the ones that are ready, each with the data the program attached to it; a block is the usual one, as in Python's own echo server ([ADR 352](adr/0352-selectors-mirrors-python-s-selectors-module.md)):

```python
a, b = Socket.socketpair()
sel = Selectors.DefaultSelector()
sel.register(a, Selectors.EVENT_READ, lambda sock: sock.recv(10).print())
b.sendall(b"hello")
sel.select(1.0).do(lambda ready: ready.at(0).data(ready.at(0).fileobj))
sel.unregister(a)
sel.get_map().len().print()
sel.close()
```

```console
$ poop watch.py
b'hello'
0
```

`select` answers a `list` of `(key, events)` tuples. A key is a named tuple of `fileobj`, `fd`, `events` and `data`, whose `fileobj` is the very object registered. `modify` changes the events or the data, `get_key` answers a file's key, and `With` closes the selector.

## Xmlrpc

Python's `xmlrpc` package is `Xmlrpc`, in scope with no import; its two modules are `Xmlrpc.client` and `Xmlrpc.server`. A proxy sends a remote procedure call as a message: any message it does not understand is the server's method of that name.

```python
proxy = Xmlrpc.client.ServerProxy("http://127.0.0.1:8000")
proxy.add(2, 3).print()
proxy.system.listMethods().print()
```

A server calls a program's blocks and the methods of a registered object:

```python
class Greeter:
    def greet(self, name):
        return "hello " + name


server = Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 8000))
server.register_function(lambda a, b: a + b, "add")
server.register_instance(Greeter())
server.register_introspection_functions()
With(lambda: server).do(lambda s: s.serve_forever())
```

A lambda is registered with a name; a method brings its own. A registered object answers only the public methods its class defines. A failure on the server reaches the caller as `Xmlrpc.client.Fault`. `Xmlrpc.client.MultiCall` gathers calls and answers a list of their results, and `DateTime` and `Binary` cross as POOP values.

## Stat

Python's `stat` module is `Stat`, in scope with no import. Its constants are `Int`s, and its functions read the `st_mode` of a `Path`'s `stat()`: the kind of file, its permission bits, and the `ls -l` spelling of both:

```python
Path("notes").mkdir()
Path("notes").chmod(0o750)
mode = Path("notes").stat().st_mode
Stat.S_ISDIR(mode).print()
Stat.filemode(mode).print()
(Stat.S_IMODE(mode) & Stat.S_IWGRP == 0).print()
```

```console
$ poop modes.py
True
drwxr-x---
True
```

## Getpass

Python's `getpass` module is `Getpass`, in scope with no import. `getpass` reads a line from the terminal without echoing it, where `input` echoes every character, and `getuser` answers the login name:

```python
Getpass.getuser().print()
token = Getpass.getpass("Token: ")
token.len().print()
```

```console
$ poop login.py
ana
Token:
7
```

Without a terminal, as when standard input is a pipe, `getpass` reads standard input and writes `Warning: Password input may be echoed.` before its prompt. The prompt goes to the terminal, or to the `File` passed as `stream`. `echo_char="*"` shows a star for each character typed.

## Pwd

Python's `pwd` module is `Pwd`, in scope with no import, on the systems Python has it: Unix. It answers what the system knows of a user, found by name or by number ([ADR 353](adr/0353-pwd-mirrors-python-s-pwd-module.md)):

```python
root = Pwd.getpwnam("root")
root.pw_uid.print()
(Pwd.getpwuid(0) == root).print()
Try(lambda: Pwd.getpwnam("nobody here")).except_(
    KeyError, lambda e: "no such user".print()
).run()
```

```console
$ poop user.py
0
True
no such user
```

An entry is a tuple that reads by name: `pw_name`, `pw_passwd`, `pw_uid`, `pw_gid`, `pw_gecos`, `pw_dir` and `pw_shell`. `Pwd.getpwall()` answers a `list` of every one.

## Grp

Python's `grp` module is `Grp`, in scope with no import, on the systems Python has it: Unix. It answers what the system knows of a group, found by name or by number ([ADR 354](adr/0354-grp-mirrors-python-s-grp-module.md)):

```python
group = Grp.getgrgid(Pwd.getpwnam("root").pw_gid)
group.gr_gid.print()
(Grp.getgrnam(group.gr_name) == group).print()
```

```console
$ poop group.py
0
True
```

An entry is a tuple that reads by name: `gr_name`, `gr_passwd`, `gr_gid` and `gr_mem`, the `list` of its members' names. `Grp.getgrall()` answers a `list` of every one.

## Termios

Python's `termios` module is `Termios`, in scope with no import, on the systems Python has it: Unix. It reads and changes how a terminal behaves ([ADR 367](adr/0367-termios-mirrors-python-s-termios-module.md)). `Os.openpty` makes a terminal to try it on; a program's own is `Sys.stdin`:

```python
master, terminal = Os.openpty()
mode = Termios.tcgetattr(terminal)
((mode.at(3) & Termios.ECHO) != 0).print()
mode.at_put(3, mode.at(3) & Termios.ECHO.bit_invert())
Termios.tcsetattr(terminal, Termios.TCSANOW, mode)
((Termios.tcgetattr(terminal).at(3) & Termios.ECHO) != 0).print()
Termios.tcsetwinsize(terminal, (24, 80))
Termios.tcgetwinsize(terminal).print()
Try(lambda: Termios.tcgetattr(Os.pipe().at(0))).except_(
    Termios.error, lambda e: e.args.at(1).print()
).run()
```

```console
$ poop echo.py
True
False
24 80
Inappropriate ioctl for device
```

`tcgetattr` answers a `list`: the input, output, control and local flags, the two speeds, and the `list` of control characters, which `Termios.VMIN` and the other `V` constants index. It is a copy, so a program changes it and hands it back with `tcsetattr`. What is changed stays changed after the program ends, so a program that turns the echo off puts the old attributes back, in a `finally_`.

## Tty

Python's `tty` module is `Tty`, in scope with no import, on the systems Python has it: Unix. It puts a terminal in the two modes a program that reads keys asks for ([ADR 368](adr/0368-tty-mirrors-python-s-tty-module.md)). `setcbreak` hands each key over as it is typed, with no echo and with control-C still a signal; `setraw` hands over everything. Both answer the attributes the terminal had, to put back:

```python
master, terminal = Os.openpty()
before = Tty.setcbreak(terminal)
Os.write(master, b"k")
Os.read(terminal, 1).print()
(Termios.tcgetattr(terminal).at(Tty.LFLAG) & Termios.ECHO).print()
Termios.tcsetattr(terminal, Termios.TCSADRAIN, before)
(Termios.tcgetattr(terminal) == before).print()
```

```console
$ poop key.py
b'k'
0
True
```

`Tty.LFLAG`, `Tty.CC` and the other five name the positions in the `list` `Termios.tcgetattr` answers, and `Tty.cfmakeraw(mode)` and `Tty.cfmakecbreak(mode)` change such a `list` in place, with no terminal. `Tty` also answers every name of `Termios`, as Python's `tty` does.

## Contextvars

Python's `contextvars` module is `Contextvars`, in scope with no import. A `ContextVar` holds one value per context: `set` answers a `Token`, which `reset` takes to put back the old value, and `With` resets it when the body ends. Each task `Async` starts runs in a copy of the context it was started from, so a value set in one task stays in that task:

```python
user = Contextvars.ContextVar("user", default="nobody")
With(lambda: user.set("ana")).do(lambda _: user.get().print())
user.get().print()


class Server(object):
    async def handle(self, name):
        user.set(name)
        Async.sleep(0).await_()
        ("handled " + user.get()).print()

    async def main(self):
        Async.gather(self.handle("ana"), self.handle("bia")).await_()


Async.run(Server().main())
ctx = Contextvars.copy_context()
ctx.run(lambda: user.set("caio"))
ctx.at(user).print()
user.get().print()
```

```console
$ poop users.py
ana
nobody
handled ana
handled bia
caio
nobody
```

A `Context` is read with `Dict`'s spelling (`at`, `get`, `includes`, `keys`, `len`) and lists only the variables the program built.

## Netrc

Python's `netrc` module is `Netrc`, in scope with no import. `Netrc.netrc` reads a `.netrc` file, `~/.netrc` when no file is named, and `authenticators` answers a machine's login, account and password, or the `default` entry's:

```python
creds = Netrc.netrc("creds")
login, account, password = creds.authenticators("ftp.example.com")
login.print()
creds.authenticators("mirror.example.org").at(0).print()
creds.hosts.keys().print()
```

```console
$ poop login.py
ana
anonymous
dict_keys(['ftp.example.com', 'default'])
```

`hosts` and `macros` are `dict`s the program may change. A malformed file raises `Netrc.NetrcParseError`, whose `msg`, `filename` and `lineno` are attributes.

## Zstd

Python's `compression.zstd` module is `Zstd`, in scope with no import. It reads and writes Zstandard streams and `.zst` files as `Bz2` and `Lzma` do theirs, with zstd's levels, its parameters as enums and its trained dictionaries:

```python
packed = Zstd.compress(b"poop " * 100, level=19)
packed.slice(0, 4).print()
Zstd.decompress(packed).len().print()
Zstd.get_frame_info(packed).decompressed_size.print()
fast = {Zstd.CompressionParameter.strategy: Zstd.Strategy.fast}
Zstd.decompress(Zstd.compress(b"hi", options=fast)).print()
Zstd.CompressionParameter.window_log.bounds().print()
```

```console
$ poop pack.py
b'(\xb5/\xfd'
500
500
b'hi'
10 31
```

## Errno

Python's `errno` module is `Errno`, in scope with no import. Each error code of the system is an `int` attribute, and `errorcode` maps a code back to its name:

```python
Errno.ENOENT.print()
Errno.errorcode.at(Errno.EACCES).print()
```

```console
$ poop codes.py
2
EACCES
```

## Keyword

Python's `keyword` module is `Keyword`, in scope with no import. It tells a word of Python's grammar from a name a program may use, which is what a program that writes POOP or Python source asks before it names something:

```python
Keyword.iskeyword("class").print()
Keyword.iskeyword("print").print()
Keyword.issoftkeyword("match").print()
Keyword.softkwlist.print()
```

```console
$ poop words.py
True
False
True
_ case lazy match type
```

`Keyword.kwlist` holds the keywords and `Keyword.softkwlist` the soft keywords, each a `list` of `str`s.

## Ipaddress

Python's `ipaddress` module is `Ipaddress`, in scope with no import. An address adds an `int` and compares as Python's does, and a network is a collection of its addresses: it answers `do`, `map`, `includes` and `at`, as a `range` does.

```python
net = Ipaddress.ip_network("192.0.2.0/29")
net.num_addresses.print()
net.includes(Ipaddress.ip_address("192.0.2.5")).print()
net.hosts().map(lambda host: str(host)).sorted().print()
(Ipaddress.ip_address("192.0.2.1") + 3).print()
net.subnets(new_prefix=30).sorted().print()
```

```console
$ poop networks.py
8
True
192.0.2.1 192.0.2.2 192.0.2.3 192.0.2.4 192.0.2.5 192.0.2.6
192.0.2.4
192.0.2.0/30 192.0.2.4/30
```

A bad address raises `Ipaddress.AddressValueError` or `Ipaddress.NetmaskValueError`, both a `ValueError` as in Python, and `int(address)` is its integer.

## Sched

Python's `sched` module is `Sched`, in scope with no import. `Sched.scheduler()` keeps a queue of calls and runs each one when its time comes. An action is a block, with its arguments given beside it:

```python
s = Sched.scheduler()
s.enter(0.2, 1, lambda: "second".print())
s.enter(0.1, 1, lambda who: ("first, " + who).print(), ("you",))
late = s.enter(0.3, 1, lambda: "never".print())
s.cancel(late)
s.run()
s.empty().print()
```

```console
$ poop reminders.py
first, you
second
True
```

The clock is `Time.monotonic` and the wait `Time.sleep` unless the program passes blocks of its own. A clock the program moves runs a day of events at once:

```python
clock = [0]
sim = Sched.scheduler(
    lambda: clock.at(0), lambda seconds: clock.at_put(0, clock.at(0) + seconds)
)
sim.enterabs(3600, 1, lambda: "an hour later".print())
sim.enterabs(60, 1, lambda: "a minute later".print())
sim.queue.at(0).time.print()
sim.run()
clock.at(0).print()
```

```console
$ poop simulated.py
60
a minute later
an hour later
3600
```

`enter` and `enterabs` answer a `Sched.Event`, a `tuple` whose six fields are attributes, which `cancel` takes back.

## Mailbox

Python's `mailbox` module is `Mailbox`, in scope with no import: an mbox file, a Maildir, an MH folder or an MMDF file, each a POOP type read and written with `Dict`'s spelling. A mailbox is a collection of its messages, and each message is an `Email` message that also answers its format's flags:

```python
box = Mailbox.mbox("inbox")
box.add("From: ana@example.com\nSubject: lunch?\n\nNoon at the usual place.\n")
box.add("From: bia@example.com\nSubject: report\n\nAttached.\n")

message = box.at(0)
message.add_flag("R")
box.at_put(0, message)
box.close()

box = Mailbox.mbox("inbox")
box.do(lambda m: (m.at("Subject") + ":" + m.get_flags()).print())
box.len().print()
```

```console
$ poop inbox.py
lunch?:R
report:
2
```

A message read from a mailbox is a copy: a changed one is written back with `at_put`. A `Maildir`'s keys are `str`, and its flags change by key:

```python
mail = Mailbox.Maildir("mail")
key = mail.add("Subject: hi\n\nhello\n")
mail.add_flag(key, "S")
mail.get_flags(key).print()
mail.at(key).get_subdir().print()
```

```console
$ poop mail.py
S
new
```

## Wave

Python's `wave` module is `Wave`, in scope with no import. `open` answers a reader or a writer for a WAV file, over a name, a `Path` or a `File` opened as bytes:

```python
w = Wave.open("tone.wav", "wb")
w.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
w.writeframes(b"\x00\x10" * 8000)
w.close()
With(lambda: Wave.open("tone.wav")).do(lambda r: r.getparams().print())
With(lambda: Wave.open("tone.wav")).do(
    lambda r: (r.getnframes() / r.getframerate()).print()
)
```

```console
$ poop tone.py
1 2 8000 8000 NONE not compressed
1.0
```

## Platform

Python's `platform` module is `Platform`, in scope with no import. It answers what the program runs on, the system and the machine, and which Python runs it:

```python
Platform.system().print()
Platform.machine().print()
Platform.python_version().print()
Platform.uname().release.print()
Platform.platform().print()
Platform.freedesktop_os_release().at("ID").print()
```

```console
$ poop where.py
Linux
x86_64
3.15.0b4
6.18.44-fc-v1362
Linux-6.18.44-fc-v1362-x86_64-with-glibc2.39
ubuntu
```

`Platform.architecture()` and `Platform.libc_ver()` read a binary, the interpreter's unless a path is given, and answer `('64bit', 'ELF')` and `('glibc', '2.39')` on such a system ([ADR 226](adr/0226-platform-reads-a-binary-s-architecture-and-libc.md)).

## Traceback

Python's `traceback` module, in part, is `Traceback`, in scope with no import. A handler formats the error it caught as the uncaught report prints it, and the program goes on:

```python
class Account(object):
    def withdraw(self, amount):
        return self.check(amount)

    def check(self, amount):
        return 100 / amount


Try(lambda: Account().withdraw(0)).except_(
    ZeroDivisionError, lambda e: Traceback.format_exc().print(end="")
).run()
"Still running".print()
```

```console
$ poop bank.py
Traceback (most recent call last):
  File "bank.py", line 9, in <block>
    Try(lambda: Account().withdraw(0)).except_(
                ~~~~~~~~~~~~~~~~~~^^^
  File "bank.py", line 3, in withdraw
    return self.check(amount)
           ~~~~~~~~~~^^^^^^^^
  File "bank.py", line 6, in check
    return 100 / amount
           ~~~~^~~~~~~~
ZeroDivisionError: division by zero
Still running
```

`format_exception(e)` answers the same lines as a `list`, and `print_exc()` writes them to standard error, or to the `File` passed as `file`. `limit` keeps the outermost frames, or the innermost when it is negative, and `chain=False` leaves out the errors this one was raised from or during. No frame or stack object reaches the program: `extract_tb`, `walk_tb` and `extract_stack` are not mirrored.

## Ssl

Python's `ssl` module is `Ssl`, in scope with no import, cut down to the context a client or a server is handed. `create_default_context` answers one that verifies the server; `cafile` adds a private authority to trust:

```python
context = Ssl.create_default_context(cafile="ca.pem")
context.minimum_version = Ssl.TLSVersion.TLSv1_3
context.minimum_version.name.print()
context.verify_mode.name.print()
context.get_ca_certs().len().print()
Try(lambda: context.set_attr("verify_mode", Ssl.CERT_NONE)).except_(
    ValueError, lambda e: e.message().print()
).run()
context.check_hostname = False
context.verify_mode = Ssl.CERT_NONE
context.verify_mode.name.print()
```

```console
$ poop tls.py
TLSv1_3
CERT_REQUIRED
1
Cannot set verify_mode to CERT_NONE when check_hostname is enabled.
CERT_NONE
```

The context goes to `Urllib.request.urlopen`, `Http.client.HTTPSConnection`, `Poplib.POP3_SSL`, `Smtplib.SMTP_SSL`, `Imaplib.IMAP4_SSL`, `Ftplib.FTP_TLS` and `Xmlrpc.client.ServerProxy` as `context` (`ssl_context` for `Imaplib`). Left out, each uses its Python module's own default: `Urllib`, `Http.client` and `Xmlrpc` verify the server with the system's certificates, while `Poplib`, `Smtplib`, `Imaplib` and `Ftplib` check no certificate, as Python's do. A certificate that fails is `Ssl.SSLCertVerificationError`. A context is configured as Python's is: verification is turned off with `check_hostname = False` and then `verify_mode = Ssl.CERT_NONE`, `minimum_version` takes any `Ssl.TLSVersion`, the old ones included, `set_ciphers` any string, and `SSLContext` any `Ssl.PROTOCOL_` constant. A context never wraps a socket.

## Warnings

Python's `warnings` module is `Warnings`, in scope with no import, and the `Warning` classes are names a program writes, as it writes `ValueError`. `warn` reports a line on standard error and goes on; `simplefilter` and `filterwarnings` decide what a warning does, `"error"` raising it; `catch_warnings`, entered with `With`, puts the filters back when its body ends, and with `record=True` hands the body the warnings instead of printing them:

```python
class Old:
    def total(self):
        Warnings.warn("Old.total is going away, use New.total", DeprecationWarning, 2)
        return 3


Old().total().print()
Warnings.simplefilter("error", RuntimeWarning)
Try(lambda: Warnings.warn("disk almost full", RuntimeWarning)).except_(
    Warning, lambda e: ("caught " + e.kind().name()).print()
).run()
With(lambda: Warnings.catch_warnings(record=True, action="always")).do(
    lambda log: [Warnings.warn("kept"), log.at(0).message.message().print()]
)
```

```console
$ poop careful.py
careful.py:7: DeprecationWarning: Old.total is going away, use New.total
  Old().total().print()
3
caught RuntimeWarning
kept
```

The line a warning names is the program's: `stacklevel` counts the program's own calls, so `2` names the caller. To a filter's `module`, the program is `__main__`. `Warnings.deprecated("use New.total")` answers a block that a program sends the block or method to mark, as Python calls the decorator, or written as `@Warnings.deprecated("use New.total")` over the method: `total = Warnings.deprecated("use New.total")(lambda self: 3)` warns at each caller's line ([ADR 208](adr/0208-a-decorator-a-mirror-holds-answers-a-block-a-program-sends-the-target.md)).

## Timeit

Python's `timeit` module is `Timeit`, in scope with no import. It runs a block many times and answers how long that took, in seconds. What it times is always a block, never code in a string:

```python
upper = Timeit.timeit(lambda: "poop".upper(), number=10_000)
("10,000 upper: {:.4f}s".format(upper)).print()

best = Timeit.repeat(lambda: "poop".upper(), repeat=5, number=10_000).min()
("best of 5: {:.4f}s".format(best)).print()

number, taken = Timeit.Timer(lambda: "poop".upper()).autorange()
("{} runs in {:.2f}s".format(number, taken)).print()
```

```console
$ poop upper.py
10,000 upper: 0.0108s
best of 5: 0.0107s
200000 runs in 0.22s
```

The timings change from one run to the next. The clock is `Timeit.default_timer`, `Time.perf_counter`, unless the program passes a block of its own as `timer`. A `setup` block runs once before the loop, and an error in the block reaches the program as itself.

## Subprocess

Python's `subprocess` is `Subprocess`, in scope with no import. It runs another program, named by a list of words, the program first, or by a line the shell reads:

```python
done = Subprocess.run(["git", "--version"], capture_output=True, text=True)
done.returncode.print()
done.stdout.strip().print()

Subprocess.check_output(["echo", "hello"], text=True).strip().print()

Try(lambda: Subprocess.run(["false"], check=True)).except_(
    Subprocess.CalledProcessError, lambda e: e.returncode.print()
).run()

Subprocess.getstatusoutput("echo shell; exit 3").repr().print()
cat = Subprocess.Popen(
    ["cat"], stdin=Subprocess.PIPE, stdout=Subprocess.PIPE, text=True
)
cat.communicate("piped").repr().print()
cat.returncode.print()
```

```console
$ poop run.py
0
git version 2.43.0
hello
1
(3, 'shell')
('piped', None)
0
```

`run` answers a `CompletedProcess`, whose `stdout` and `stderr` are `bytes`, or `str`s when `text` is true, and none unless they were captured. `check_output` answers the output and raises `CalledProcessError` on a status other than 0; `call` and `check_call` answer the exit status. A lone `str` is a program's name, as in Python, unless `shell=True` hands it to `/bin/sh`; `getoutput` and `getstatusoutput` always do. `Subprocess.Popen` holds a running program: its `stdin`, `stdout` and `stderr` are `File`s when they are `Subprocess.PIPE`, and it answers `poll`, `wait`, `communicate`, `send_signal`, `terminate` and `kill`. The program runs with the user's rights and no sandbox ([ADR 194](adr/0194-subprocess-runs-other-programs-from-a-list-of-words.md), [ADR 222](adr/0222-subprocess-runs-a-command-line-a-shell-and-popen.md)).

## Os

Python's `os` is `Os`, in scope with no import: the working directory, a directory's entries, `mkdir`, `remove` and `rename`, the environment as `environ`, `os.path` as `Os.path`, the calls that start, replace, signal and wait for a process, with the file descriptors they pass around, and every other public name of `os`.

```python
Os.mkdir("notes")
Os.path.join("notes", "todo.txt").print()
Path("notes/todo.txt").write_text("buy milk")
Os.listdir("notes").print()
Os.rename("notes/todo.txt", "notes/done.txt")
Os.path.splitext("notes/done.txt").repr().print()
Os.path.getsize("notes/done.txt").print()
Os.remove("notes/done.txt")

Os.environ.at_put("GREETING", "hello")
Os.environ.get("GREETING").print()
Subprocess.check_output(["sh", "-c", "echo $GREETING"], text=True).strip().print()
```

```console
$ poop files.py
notes/todo.txt
todo.txt
('notes/done', '.txt')
8
hello
hello
```

`Os.environ` is read and written with `Dict`'s spelling, its keys and values `str`s, and a write reaches the programs `Subprocess` runs afterwards. `Os.path` holds `os.path`'s functions and constants ([ADR 195](adr/0195-os-is-an-injected-class-mirroring-files-directories-and-the-environment.md)).

A path may be a `bytes`, as in Python, and then `Os` answers `bytes` names ([ADR 253](adr/0253-os-and-shutil-take-a-bytes-path.md)):

```python
Os.mkdir(b"notes")
Path("notes/todo.txt").write_text("buy milk")
Os.listdir(b"notes").print()
Os.path.join(b"notes", b"todo.txt").print()
```

```console
$ poop bytes_paths.py
b'todo.txt'
b'notes/todo.txt'
```

A process is started, replaced and waited for as in Python:

```python
Os.system("exit 3").print()
pid = Os.fork()
(pid == 0).if_true(lambda: Os.execvp("echo", ["echo", "from the child"]))
Os.WEXITSTATUS(Os.waitpid(pid, 0).at(1)).print()
Os.spawnlp(Os.P_WAIT, "sh", "sh", "-c", "exit 4").print()
ends = Os.pipe()
Os.write(ends.at(1), b"through a pipe")
Os.close(ends.at(1))
With(lambda: Os.fdopen(ends.at(0), "rb")).do(lambda f: f.read().print())
```

```console
$ poop processes.py
768
from the child
0
4
b'through a pipe'
```

`system`, `popen`, `fork`, `abort`, the `exec*` and `spawn*` families, `kill`, `killpg`, `wait`, `waitpid`, the `W*` helpers, `getpid`, `getppid`, and the descriptors' `open`, `close`, `read`, `write`, `pipe` and `fdopen` answer as `os`'s do. `os._exit` has no POOP form, since a leading underscore is never sent: a forked child that must not run the rest of the program replaces itself with an `exec*` call ([ADR 223](adr/0223-os-starts-replaces-signals-and-waits-for-processes.md)).

The rest of `os` answers as Python's does ([ADR 248](adr/0248-os-mirrors-the-rest-of-python-s-os-through-one-bridge.md)). `Os.stat` answers a tuple whose fields read by name, `Os.scandir` an iterator of entries, and `Os.walk` a tuple for each directory, whose list of subdirectories the program prunes:

```python
Os.makedirs("site/docs/drafts", exist_ok=True)
Os.makedirs("site/.git/objects", exist_ok=True)
Path("site/docs/index.md").write_text("# Home")
Os.getenv("EDITOR", "vi").print()
Os.stat("site/docs/index.md").st_size.print()

Os.walk("site").do(
    lambda step: [
        step.at(1).includes(".git").if_true(lambda: step.at(1).remove(".git")),
        step.at(1).sort(),
        Os.path.relpath(step.at(0), "site").print(),
    ]
)
With(lambda: Os.scandir("site/docs")).do(
    lambda entries: list(entries).map(lambda e: e.name).sorted().print()
)
```

```console
$ poop tree.py
vi
6
.
docs
docs/drafts
drafts index.md
```

A kind a function refuses is refused in POOP's words: `Os.chmod(".", "x")` answers `#chmod cannot take a str and a str`. `Os.environb` is the environment in `bytes`, and `Os.error` is `OSError`.

## Unittest

Python's `unittest` is `Unittest`, in scope with no import. A program subclasses `Unittest.TestCase`, names each test `test_…`, and `Unittest.main()` runs them all:

```python
class Stack(object):
    def __init__(self):
        self.items = []

    def push(self, item):
        self.items.append(item)
        return self

    def pop(self):
        return self.items.pop()


class TestStack(Unittest.TestCase):
    def setUp(self):
        self.stack = Stack()

    def test_pop_answers_the_last_push(self):
        self.assertEqual(self.stack.push(1).push(2).pop(), 2)

    def test_pop_on_empty_fails(self):
        self.assertRaises(IndexError, lambda: self.stack.pop())

    def test_items_keep_their_order(self):
        self.assertEqual(self.stack.push(1).push(2).items, [2, 1])


Unittest.main()
```

```console
$ poop test_stack.py
F..
======================================================================
FAIL: test_items_keep_their_order (TestStack.test_items_keep_their_order)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "test_stack.py", line 24, in test_items_keep_their_order
    self.assertEqual(self.stack.push(1).push(2).items, [2, 1])
    ~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: Lists differ: [1, 2] != [2, 1]

First differing element 0:
1
2

- [1, 2]
+ [2, 1]

----------------------------------------------------------------------
Ran 3 tests in 0.001s

FAILED (failures=1)
$ echo $?
1
```

The report, the asserts' sentences and the exit status are CPython's, and the traceback shows the program's frames alone. `setUp` and `tearDown` run around each test, on a fresh instance. A `@classmethod` `setUpClass` and `tearDownClass` run once around a class's tests, and blocks bound to `setUpModule` and `tearDownModule`, `setUpModule = lambda: ...`, once around the whole run; a failure in one is reported as `ERROR: setUpClass (__main__.TestStack)`, as Python's is. `skip`, `skipIf`, `skipUnless` and `expectedFailure` are sent the test, as Python's decorators are called, `test_later = Unittest.skip("why")(lambda self: ...)`, and `assertRaises` takes a block and answers the error it caught. `Unittest.main(verbosity=2)` names each test as it runs, and `Unittest.main(exit=False)` answers the run instead of ending the program ([ADR 196](adr/0196-unittest-runs-a-program-s-test-cases.md)).

`Unittest.IsolatedAsyncioTestCase` runs tests written with `async def`, each in an event loop of its own, which `asyncSetUp`, `asyncTearDown` and the cleanups share ([ADR 347](adr/0347-unittest-holds-isolatedasynciotestcase.md)):

```python
class TestQueue(Unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.queue = Async.Queue()
        self.addCleanup(lambda: "closed".print())

    async def test_get(self):
        self.queue.put(1).await_()
        self.assertEqual(self.queue.get().await_(), 1)


Unittest.main()
```

`subTest` answers a manager for `With`. A failure in its body is reported alone, with the values it was given, and the test goes on ([ADR 324](adr/0324-subtest-answers-a-manager-with-enters.md)):

```python
class TestEven(Unittest.TestCase):
    def test_even(self):
        [2, 3, 4].do(
            lambda n: With(lambda: self.subTest(n=n)).do(
                lambda _: self.assertEqual(n % 2, 0)
            )
        )


Unittest.main()
```

```console
$ poop test_even.py
F
======================================================================
FAIL: test_even (TestEven.test_even) (n=3)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "test_even.py", line 5, in <block>
    lambda _: self.assertEqual(n % 2, 0)
              ~~~~~~~~~~~~~~~~^^^^^^^^^^
AssertionError: 1 != 0

----------------------------------------------------------------------
Ran 1 test in 0.001s

FAILED (failures=1)
```

`Unittest.mock` is Python's `unittest.mock`. A mock answers every message with another mock, records what it was sent, and checks it afterwards ([ADR 362](adr/0362-unittest-holds-mock.md)):

```python
charge = lambda gateway, amount: gateway.send(amount, currency="EUR")

gateway = Unittest.mock.Mock()
gateway.send.return_value = "paid"
charge(gateway, 5).print()
gateway.send.assert_called_once_with(5, currency="EUR")
gateway.mock_calls.print()
Try(lambda: gateway.send.assert_called_with(6)).except_(
    AssertionError, lambda e: e.message().print()
).run()
```

```text
paid
call.send(5, currency='EUR')
expected call not found.
Expected: send(6)
  Actual: send(5, currency='EUR')
```

A `side_effect` is a block, an error or a list of answers, one a call. A `MagicMock` also answers operators, `With` and a walk, each configured by its Python name. `patch.dict` puts back what a dict held:

```python
prices = {"tea": 1}
With(lambda: Unittest.mock.patch.dict(prices, pie=2)).do(lambda _: prices.print())
prices.print()

basket = Unittest.mock.MagicMock(**{"__len__.return_value": 3})
basket.total.side_effect = [10, ValueError("closed")]
(basket + 1).print()
basket.total().print()
Try(lambda: basket.total()).except_(ValueError, lambda e: e.message().print()).run()
```

```text
{'tea': 1, 'pie': 2}
{'tea': 1}
<MagicMock name='mock.__add__()'>
10
closed
```

`patch` puts a mock where the program finds something, and takes it out when the block ends. It may replace a message of a mirrored module, such as `Os.getcwd`, which a program cannot assign. Sent a test, it runs that test with the patch in place ([ADR 363](adr/0363-a-patch-replaces-a-message-of-a-mirrored-module.md)):

```python
class Mail:
    def send(self, to, text):
        "over the network".print()


class Report:
    def run(self):
        Mail().send("ana", Os.getcwd())


class TestReport(Unittest.TestCase):
    def test_send(self):
        With(lambda: Unittest.mock.patch.object(Os, "getcwd", return_value="/srv")).do(
            lambda _: self.sends("/srv")
        )

    def sends(self, text):
        With(lambda: Unittest.mock.patch("__main__.Mail", autospec=True)).do(
            lambda mail: (
                Report().run(),
                mail.return_value.send.assert_called_once_with("ana", text),
            )
        )

    def test_read(self):
        self.assertEqual(Path("notes").open().read(), "tea")

    test_read = Unittest.mock.patch.object(
        Path, "open", Unittest.mock.mock_open(read_data="tea")
    )(test_read)


Unittest.main()
```

An `AsyncMock` answers a coroutine:

```python
class Poll:
    async def run(self, fetch):
        fetch().await_().print()
        fetch.assert_awaited_once_with()


Async.run(Poll().run(Unittest.mock.AsyncMock(return_value="ready")))
```

```text
ready
```

## Cmd

Python's `cmd` module is `Cmd`, in scope with no import. A program builds a line-oriented shell as a Python program does: it subclasses `Cmd.Cmd` and answers one `do_*` method per command. The rest of the line reaches the method as a `str`, a command's docstring is its help, and a command that answers `True` ends the loop:

```python
class Todo(Cmd.Cmd):
    intro = "A to-do list. Type help or ? to list commands."
    prompt = "(todo) "

    def preloop(self):
        self.items = []

    def do_add(self, arg):
        """Add an item: add ITEM."""
        self.items.append(arg)

    def do_list(self, arg):
        """List the items."""
        self.items.do(lambda item: ("- " + item).print())

    def do_quit(self, arg):
        """Leave."""
        return True


Todo().cmdloop()
```

```console
$ poop todo.py
A to-do list. Type help or ? to list commands.
(todo) add milk
(todo) add bread
(todo) list
- milk
- bread
(todo) help add
Add an item: add ITEM.
(todo) quit
```

A `help_*` method answers `help` for its topic, and `default`, `emptyline`, `precmd`, `postcmd`, `preloop` and `postloop` are overridden as in Python. `Cmd.Cmd(stdin=..., stdout=...)` reads and writes other files, such as `Io.StringIO`, when `use_rawinput` is false.

## Stringprep

Python's `stringprep` module is `Stringprep`, in scope with no import. It holds the tables of RFC 3454, which a program that prepares a user name or a password for comparison reads one character at a time:

```python
Stringprep.in_table_c11(" ").print()
Stringprep.in_table_b1("\u00ad").print()
Stringprep.map_table_b3("ß").print()
Stringprep.in_table_d1("א").print()
```

```console
$ poop prep.py
True
True
ss
True
```

Each `in_table_*` answers a `bool` and each `map_table_*` a `str`; every one takes a `str` of one character.

## Pickletools

Python's `pickletools` module is `Pickletools`, in scope with no import. It reads the `bytes` `Pickle.dumps` answers, for a program that wants to see what a pickle holds before it loads one, or to make one smaller:

```python
p = Pickle.dumps([1, "a"], 2)
Pickletools.dis(p)
Pickletools.genops(p).at(5).print()
Pickletools.optimize(p).len().print()
```

```console
$ poop ops.py
    0: \x80 PROTO      2
    2: ]    EMPTY_LIST
    3: q    BINPUT     0
    5: (    MARK
    6: K        BININT1    1
    8: X        BINUNICODE 'a'
   14: q        BINPUT     1
   16: e        APPENDS    (MARK at 5)
   17: .    STOP
highest protocol among opcodes = 2
BINUNICODE a 8
14
```

`genops` answers a `list` of `(name, arg, pos)` tuples, one per opcode. `dis(pickle, out=Io.StringIO())` writes to a file instead.

## Linecache

Python's `linecache` module is `Linecache`, in scope with no import. It answers one line of a text file, read once and kept, which is what a program that quotes a file by line number, as an error report does, asks for:

```python
Path("notes.txt").write_text("one\ntwo\nthree\n")
Linecache.getline("notes.txt", 2).strip().print()
Linecache.getline("notes.txt", 9).len().print()
```

```console
$ poop quote.py
two
0
```

A line keeps its newline, and a line or a file that is not there is the empty `str`. `Linecache.checkcache()` reads again a file that changed on disk, and `Linecache.clearcache()` forgets them all.

## Fileinput

Python's `fileinput` module is `Fileinput`, in scope with no import. `Fileinput.input` walks the lines of every file it is given, one after the other, and knows which file and which line it is on; given none, it reads the files named after the program, or standard input ([ADR 351](adr/0351-fileinput-mirrors-python-s-fileinput-module.md)):

```python
Path("a.txt").write_text("one\ntwo\n")
Path("b.txt").write_text("three\n")
With(lambda: Fileinput.input(["a.txt", "b.txt"])).do(
    lambda lines: lines.do(
        lambda line: f"{lines.filename()}:{lines.filelineno()}: {line}".print(end="")
    )
)
With(lambda: Fileinput.input("a.txt", inplace=True)).do(
    lambda lines: lines.do(lambda line: line.upper().print(end=""))
)
Path("a.txt").read_text().print(end="")
```

```console
$ poop lines.py
a.txt:1: one
a.txt:2: two
b.txt:1: three
ONE
TWO
```

With `inplace=True`, what the program prints goes to the file it is reading, and `backup=".bak"` keeps the old one. `openhook` is a block that opens each file: `Fileinput.hook_compressed` reads a `.gz` or a `.bz2` as the text it holds. `nextfile` goes on to the next file.

## Queue

Python's `queue` module is `Queue`, in scope with no import. It holds four queues, `Queue.Queue`, `Queue.LifoQueue`, `Queue.PriorityQueue` and `Queue.SimpleQueue`, and the three exceptions they raise. A program that hands work from one part to another in order, or by priority, keeps it in one:

```python
jobs = Queue.PriorityQueue()
jobs.put((2, "write the report"))
jobs.put((1, "fix the build"))
jobs.get().print()
jobs.task_done()
Try(lambda: Queue.Queue().get(False)).except_(
    Queue.Empty, lambda e: "nothing to do".print()
).run()
```

```console
$ poop jobs.py
1 fix the build
nothing to do
```

A queue is how `Threading` threads hand each other work, and it waits as Python's does: `get` on an empty queue waits until another thread puts, `put` on a full one until another thread takes, each for `timeout` seconds when one is given, and `join` until every item put has had its `task_done`. `get(False)` and `get_nowait` raise `Queue.Empty` at once instead. `Async.Queue` is the queue to wait on between coroutines.

## Atexit

Python's `atexit` module is `Atexit`, in scope with no import. A program registers a block to run when the interpreter exits, after the program ends, whether it ended well or with an error, which is where it writes a summary or tidies what it made:

```python
Atexit.register(lambda: "saved".print())
Atexit.register(lambda who: ("bye, " + who).print(), "Ana")
"working".print()
```

```console
$ poop tidy.py
working
bye, Ana
saved
```

The blocks run last registered first, and take the arguments given to `register`. `Atexit.unregister(block)` takes a block back. A block that fails is reported on standard error, and the others still run, even when the one that fails calls `exit()`.

## Webbrowser

Python's `webbrowser` module is `Webbrowser`, in scope with no import. It hands a URL to the user's browser, which is how a program that just served a page, or wrote a report as HTML, shows it:

```python
Webbrowser.open_new_tab("https://python.org").print()
```

```console
$ poop show.py
True
```

`open`, `open_new` and `open_new_tab` answer whether a browser took the URL. `Webbrowser.get()` answers the browser itself, or the one named, as in `Webbrowser.get("firefox")`, and raises `Webbrowser.Error` when there is none. The URL goes to the browser with no sandbox.

## Mmap

Python's `mmap` module is `Mmap`, in scope with no import. It maps a file into memory, so a program reads and changes the file's bytes where they lie, without reading the whole file first or writing it back:

```python
Path("data.bin").write_bytes(b"hello world")
f = Path("data.bin").open("r+b")
m = Mmap.mmap(f, 0)
m.find(b"world").print()
m.at_put(0, 72)
m.slice(0, 5).print()
m.close()
f.close()
Path("data.bin").read_bytes().print()
```

```console
$ poop patch.py
6
b'Hello'
b'Hello world'
```

A map is built from a file opened as bytes, from a descriptor such as `f.fileno()`, as Python's is, or from `-1` for memory no file backs ([ADR 355](adr/0355-a-descriptor-goes-where-python-takes-one.md)). It answers `at`, `at_put` and `slice` where Python subscripts it, and Python's `read`, `write`, `seek`, `find`, `resize` and the rest. `With(lambda: m)` closes it.

## Threading

Python's `threading` module is `Threading`, in scope with no import. A thread runs a block beside the program, which is how a program waits on several slow things at once, and a lock keeps two threads from changing the same value together:

```python
lock = Threading.Lock()
squares = []
work = lambda n: With(lambda: lock).do(lambda _: squares.append(n * n))
threads = list(range(4).map(lambda n: Threading.Thread(target=work, args=(n,))))
threads.do(lambda t: t.start())
threads.do(lambda t: t.join())
squares.sorted().print()
Threading.Thread(target=lambda: 1 / 0, name="worker-1").start()
```

```console
$ poop squares.py
0 1 4 9
Exception in thread worker-1:
Traceback (most recent call last):
  File "squares.py", line 8, in <block>
    Threading.Thread(target=lambda: 1 / 0, name="worker-1").start()
                                    ~~^~~
ZeroDivisionError: division by zero
```

A thread's block is handed the POOP values in `args` and `kwargs`, and a subclass of `Threading.Thread` overrides `run` instead. `Lock`, `RLock`, `Condition`, `Semaphore`, `BoundedSemaphore`, `Event`, `Barrier`, `Timer` and `local` are Python's. An error a thread raises is printed as the uncaught report prints one, or handed to the block a program assigns to `Threading.excepthook`, which is told of a `SystemExit` too; without one, `SystemExit` ends a thread in silence. The program ends when its last thread that is not a daemon ends, however the main thread ended: an error the main thread raised is reported then.

## Concurrent

Python's `concurrent.futures` module is `Concurrent.futures`, in scope with no import. A `ThreadPoolExecutor` runs a program's blocks on a pool of threads and a `ProcessPoolExecutor` runs each call in a child process; `submit` answers a `Future`, and `map`, `wait` and `as_completed` are Python's ([ADR 257](adr/0257-concurrent-futures-runs-blocks-on-threads-and-forked-children.md)):

```python
cf = Concurrent.futures
With(lambda: cf.ThreadPoolExecutor(max_workers=4)).do(
    lambda pool: list(pool.map(lambda n: n * n, [1, 2, 3])).repr().print()
)
pool = cf.ProcessPoolExecutor()
job = pool.submit(lambda: 1 // 0)
Try(lambda: job.result()).except_(
    ZeroDivisionError, lambda e: e.message().print()
).run()
pool.shutdown()
```

```console
$ poop squares.py
[1, 4, 9]
division by zero
```

A block does not pickle, so a `ProcessPoolExecutor` forks a child for each call, as `Multiprocessing.Pool` does; its `mp_context` is `Multiprocessing.get_context("fork")` or none. A program's subclass of `Concurrent.futures.Executor` answers `submit`, and inherits `map` and `With`.

## Weakref

Python's `weakref` module is `Weakref`, in scope with no import. A reference, a proxy, the two weak dictionaries, `WeakSet`, `WeakMethod` and `finalize` are Python's own, so an object goes when the last strong reference to it goes, as in Python ([ADR 258](adr/0258-weakref-mirrors-python-s-weakref-module.md)):

```python
class Image:
    def __init__(self, name):
        self.name = name


cache = Weakref.WeakValueDictionary()
img = Image("logo")
cache.at_put("logo", img)
ref = Weakref.ref(img, lambda r: "the image is gone".print())
ref().name.print()
cache.len().print()
img = None
ref().print()
cache.len().print()
```

```console
$ poop cache.py
logo
1
the image is gone
None
0
```

An instance of a program's class can be referenced weakly, and so can a `set`, a `deque`, a block, a `Thread` and whatever else Python refers to weakly; an `int`, a `str`, a `list` or a `dict` cannot, and `Weakref.ref(5)` raises `TypeError`, as in Python. A proxy forwards every message to its object and raises `ReferenceError` once the object is gone.

## Abc

Python's `abc` module is `Abc`, in scope with no import. A class that extends `Abc.ABC` cannot be created while a method marked with `@Abc.abstractmethod` has no implementation, by it or by a class it extends ([ADR 269](adr/0269-abc-mirrors-python-s-abc-module.md)):

```python
class Shape(Abc.ABC):
    @Abc.abstractmethod
    def area(self):
        pass

    def describe(self):
        f"area {self.area()}".print()


class Square(Shape):
    def __init__(self, side):
        self.side = side

    def area(self):
        return self.side * self.side


Square(3).describe()
Try(lambda: Shape()).except_(TypeError, lambda e: e.print()).run()
```

```console
$ poop shapes.py
area 9
TypeError: Shape is abstract and cannot be created — it has no implementation for #area
```

`abstractmethod` also marks a method under `classmethod` or `property`, and `Abc.update_abstractmethods(cls)` reads again what a class leaves abstract after a method is added to it. `ABCMeta`, and with it `register` and `get_cache_token`, is left out, since every POOP class has the one metaclass.

## Typing

Python's `typing` module is `Typing`, in scope with no import. An annotation is written as in Python ([ADR 273](adr/0273-an-annotation-takes-python-s-own-notation.md)), with `Typing.` before each of `typing`'s names, and those names are `typing`'s own objects, so `dataclass` reads a `ClassVar` as a class variable ([ADR 274](adr/0274-typing-mirrors-python-s-typing-module.md)):

```python
@dataclass
class Point:
    x: int
    tag: Typing.Optional[str] = None
    made: Typing.ClassVar[int] = 0

    def moved(self, by: Typing.Callable[[int], int]) -> Typing.Self:
        return Point(by(self.x), self.tag)


Point(1, "a").moved(lambda n: n + 1).print()
Typing.cast(int, "seven").print()
Try(lambda: Typing.assert_never(3)).except_(AssertionError, lambda e: e.print()).run()
```

```console
$ poop points.py
Point(x=2, tag='a')
seven
AssertionError: Expected code to be unreachable, but got: 3
```

`Typing.reveal_type(obj)` writes `Runtime type is 'int'` to standard error and answers `obj`, `Typing.TYPE_CHECKING` is false, and `TypeVar`, `ParamSpec`, `TypeVarTuple` and `NewType` take a string for the name. `overload`, `final`, `override`, `no_type_check`, `disjoint_base` and `dataclass_transform` hand back what they mark. What `TypeVar` answers, and every annotation name, is `typing`'s own object: `str(T)` reads `~T`, and it does not answer POOP's messages. `Generic`, `Protocol`, `runtime_checkable` and `TypeAliasType` are `typing`'s own, and a class that extends `Typing.Generic[T]` or `Typing.Protocol` is a POOP class. `Typing.NamedTuple` builds a POOP `namedtuple` and `Typing.TypedDict` a class whose call answers a POOP `dict`, from a class body or a call. `class Box[T]` and `type X = int` are written as in Python ([ADR 275](adr/0275-generic-classes-and-type-aliases-are-written-as-in-python.md)). `get_type_hints`, `get_origin`, `get_args` and the other readers of annotations are left out. A subscript outside an annotation, a base list or a type alias stays refused.

## Signal

Python's `signal` module is `Signal`, in scope with no import. A handler is a block, called on the main thread with the signal's number and `None` where Python passes the frame, so a program can stop cleanly when it is asked to, or wake when a timer fires:

```python
Signal.signal(
    Signal.SIGALRM, lambda signum, frame: ("got " + Signal.Signals(signum).name).print()
)
Signal.setitimer(Signal.ITIMER_REAL, 0.1)
Signal.pause()
Signal.strsignal(Signal.SIGALRM).print()
Signal.signal(Signal.SIGUSR1, 5)
```

```console
$ poop alarm.py
got SIGALRM
Alarm clock
Traceback (most recent call last):
  File "alarm.py", line 7, in <module>
    Signal.signal(Signal.SIGUSR1, 5)
    ~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^
TypeError: #signal's handler must be Signal.SIG_IGN, Signal.SIG_DFL or a block taking the signal number and the frame, got an int
```

An error a handler raises reaches the program as raised, with its class and its cause, whatever call it interrupted: a `Time.sleep`, an `Os.read` or a `Subprocess.run`.

`Signal.SIG_IGN` and `Signal.SIG_DFL` ignore a signal or put its default back, and `Signal.default_int_handler` is the one that turns Ctrl-C into `KeyboardInterrupt`. `Signals`, `Handlers` and `Sigmasks` are Python's enums, and every member is also an attribute of `Signal`. The masks, the waits and the interval timers are Python's too, and so are `set_wakeup_fd` and `pidfd_send_signal`, which take a file descriptor ([ADR 355](adr/0355-a-descriptor-goes-where-python-takes-one.md)).

## Multiprocessing

Python's `multiprocessing` module is `Multiprocessing`, in scope with no import. A process runs a block in a child of the program, beside it, and sends its results back through a `Queue` or a `Pipe`:

```python
results = Multiprocessing.Queue()
work = lambda n: results.put([n, n * n, Multiprocessing.current_process().name])
workers = list(range(3).map(lambda n: Multiprocessing.Process(target=work, args=(n,))))
workers.do(lambda p: p.start())
got = list(range(3).map(lambda _: results.get()))
workers.do(lambda p: p.join())
got.sorted().do(lambda row: row.print())
Multiprocessing.get_context("spawn").Process(target=work, args=(9,)).start()
```

```console
$ poop squares.py
0 0 Process-1
1 1 Process-2
2 4 Process-3
Traceback (most recent call last):
  File "squares.py", line 8, in <module>
    Multiprocessing.get_context("spawn").Process(target=work, args=(9,)).start()
    ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^^
PicklingError: a 'spawn' process is sent its target pickled, and a block does not pickle — a block runs in a 'fork' process, from Multiprocessing.get_context('fork')
```

A block runs in a "fork" process, a copy of the program. Python sends a "spawn" or "forkserver" child its target pickled, and a block does not pickle, so the last line fails. A program that chooses no start method gets "fork" wherever the system has it, though Python 3.14 made "forkserver" the default on Linux and "spawn" is the default on macOS. A value on a queue or a pipe crosses as `Pickle` writes it. `Lock`, `RLock`, `Semaphore`, `BoundedSemaphore`, `Condition`, `Event` and `Barrier` are Python's and shared by the processes.

A `Pool` runs a block over many arguments in worker processes, as Python's does. It forks its workers for each call, so the block can be made after the pool, and an error a worker raises is raised again in the program with its class ([ADR 249](adr/0249-a-pool-forks-its-workers-for-each-call.md)):

```python
With(lambda: Multiprocessing.Pool(4)).do(
    lambda pool: [
        pool.map(lambda n: n * n, range(8)).print(),
        pool.starmap(lambda a, b: a**b, [(2, 3), (3, 2)]).print(),
        pool.apply_async(
            lambda: Multiprocessing.current_process().name.startswith("ForkPoolWorker")
        )
        .get()
        .print(),
        Try(lambda: pool.map(lambda n: 10 // n, [5, 0]))
        .except_(ZeroDivisionError, lambda e: e.message().print())
        .run(),
    ]
)
```

```console
$ poop pool.py
0 1 4 9 16 25 36 49
8 9
True
division by zero
```

`imap` and `imap_unordered` answer iterators, and `map_async`, `starmap_async` and `apply_async` answer a result whose `get` waits for the answer. A worker's own state does not last from one call to the next, since each call's workers are new.

A `Manager` forks a server that holds values the processes share, and answers proxies that send it each message, as Python's does. The server holds POOP values, so a proxy's arguments and answers cross as `Pickle` writes them. A message that takes a block runs on a copy of the value, and one that would change the value that way is refused ([ADR 250](adr/0250-a-manager-holds-poop-values-in-a-forked-server.md)):

```python
manager = Multiprocessing.Manager()
seen = manager.list()
totals = manager.dict()
lock = manager.Lock()
count = manager.Value("i", 0)


class Worker(Multiprocessing.Process):
    def __init__(self, n):
        super().__init__()
        self.n = n

    def run(self):
        seen.append(self.n)
        totals.at_put(self.n, self.n * self.n)
        With(lambda: lock).do(lambda _: count.set(count.get() + 1))


workers = list(range(4).map(lambda n: Worker(n)))
workers.do(lambda w: w.start())
workers.do(lambda w: w.join())
seen.sorted().print()
list(totals.keys().sorted().map(lambda k: totals.at(k))).print()
count.value.print()
Try(lambda: seen.sort(key=lambda n: n.negated())).except_(
    Pickle.PicklingError, lambda e: e.message().print()
).run()
manager.shutdown()
```

```console
$ poop manager.py
0 1 2 3
0 1 4 9
4
#sort changes a value its manager holds, and its block does not pickle to run there
```

`Namespace` reads and writes its fields as attributes, `Value` answers `get`, `set` and `value`, and the locks' proxies are entered by `With`. `Condition.wait_for` runs its block in the program, as Python's does.

`Value` and `Array` hold C values in memory the processes share, with a lock that `get_lock` answers, as Python's do. A typecode names the C type, `"i"` for an `int` and `"d"` for a `float`, and an item is read and written as a POOP value ([ADR 251](adr/0251-shared-ctypes-hold-c-values-the-processes-share.md)):

```python
hits = Multiprocessing.Value("i", 0)
squares = Multiprocessing.Array("d", 4)


class Worker(Multiprocessing.Process):
    def __init__(self, n):
        super().__init__()
        self.n = n

    def run(self):
        With(lambda: hits.get_lock()).do(lambda _: self.count())
        squares.at_put(self.n, self.n**2 / 2)

    def count(self):
        hits.value = hits.value + 1


workers = list(range(4).map(lambda n: Worker(n)))
workers.do(lambda w: w.start())
workers.do(lambda w: w.join())
hits.value.print()
list(squares).print()
hits.print()
```

```console
$ poop shared.py
4
0.0 0.5 2.0 4.5
<Synchronized wrapper for c_int(4)>
```

`RawValue` and `RawArray`, and `lock=False`, answer the value with no lock, named for its C type, as `c_int` and `c_double_Array_4`. A `"c"` array's text is its `value` and `raw`.

## Sys

Python's `sys` module is `Sys`, in scope with no import. `argv` holds the program's arguments, the three streams are `File`s opened as text, and every `#print` takes `file`, so a program can read its input, report on standard error and end with a status:

```python
Sys.argv.repr().print()
Sys.stdin.do(lambda line: line.upper().print(end=""))
"done".print(file=Sys.stderr)
Sys.exit(Sys.argv.len() - 1)
```

```console
$ printf 'one\ntwo\n' | poop upper.py a b
['upper.py', 'a', 'b']
ONE
TWO
done
$ echo $?
2
```

`Sys.stdout = Io.StringIO()` puts a stream in place, as Python's assignment does, and `Sys.version_info`, `Sys.platform` and `Sys.maxsize` read as Python's. The names that hand a program the interpreter's own machinery, as `modules`, `path`, `settrace` and `getrefcount`, are left out ([ADR 254](adr/0254-sys-mirrors-what-a-program-reads-of-its-run.md)).
