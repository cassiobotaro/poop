<p align="center">
  <img src="poop.png" alt="POOP logo" width="600">
</p>

# POOP 💩

**P**ython **O**bject **O**riented **P**rogramming: Python 3.15, infected by Smalltalk.

In POOP there is no `if`, no `for`, no `print()`. Every literal is an object, and every operation is a message sent to one. `True` decides for itself, a list walks itself, a string prints itself.

```python
"Hello, World!".print()
```

POOP runs 74 validators on every program, and each one that refuses tells you what to write instead:

```console
$ poop loop.py
poop: for loops are forbidden — use col.do(block) instead
  1 | for i in range(3):
    | ^
```

POOP is a playground for exploring message passing without leaving Python, not a production tool. It is not on PyPI and has no releases: clone it and play.

## Try it

```bash
git clone https://github.com/cassiobotaro/poop.git
cd poop
uv sync
uv run poop examples/basics/fizzbuzz.py
```

Run `uv run poop` with no arguments for the REPL. `:methods "abc"` lists what an object understands, and `:explain if` says why a construct is gone and what replaces it.

## FizzBuzz, the POOP way

```python
range(1, 16).do(
    lambda i: (i % 15 == 0).if_true_if_false(
        lambda: "FizzBuzz".print(),
        lambda: (i % 3 == 0).if_true_if_false(
            lambda: "Fizz".print(),
            lambda: (i % 5 == 0).if_true_if_false(
                lambda: "Buzz".print(),
                lambda: i.print(),
            ),
        ),
    )
)
```

The range is asked to `do` something for each number. Each comparison answers a Boolean, and the Boolean picks which block to run.

## The ten essentials

| Python | POOP |
|---|---|
| `print(x)` | `x.print()` |
| `if cond: …` / `else:` | `cond.if_true(lambda: …)` / `cond.if_true_if_false(lambda: …, lambda: …)` |
| `for x in col: …` | `col.do(lambda x: …)` |
| `while cond: …` | `(lambda: cond).while_true(lambda: …)` |
| `len(x)` | `x.len()` |
| `x[i]` | `x.at(i)` |
| `x[a:b]` | `x.slice(a, b)` |
| `not x` | `x.not_()` |
| `x and y` / `x or y` | `x.and_(lambda: y)` / `x.or_(lambda: y)` |
| `-x` | `x.negated()` |

## Async methods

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
(half + third).numerator().print()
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
Color(2).name().print()
Color.do(lambda c: c.value().print())
(Perm.R | Perm.W).print()
(Perm.R | Perm.W).contains(Perm.X).print()
```

```console
$ poop colors.py
Color.RED
GREEN
1
2
Perm.R|W
False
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
<count>
```

## Bisect

Python's `bisect` module is `Bisect`, in scope with no import. Its messages search a sorted `list` or `tuple`, and `insort` keeps a `list` sorted in place:

```python
scores = [60, 70, 80, 90]
"FDCBA".at(Bisect.bisect(scores, 85)).print()
ranking = [3, 8, 15]
Bisect.insort(ranking, 10)
ranking.print()
Bisect.bisect_left(ranking, 8).print()
people = [("ann", 20), ("bob", 31), ("cid", 45)]
Bisect.bisect(people, 30, key=lambda p: p.at(1)).print()
```

```console
$ poop grades.py
B
3 8 10 15
1
1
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

## Learn by example

[`examples/`](examples/) goes from hello world to the whole Gang of Four catalogue: Composite in place of `isinstance`, State in place of `if`, Null Object in place of `None` checks.

## Where to next

- [`examples/`](examples/): every example program, grouped by what it teaches
- [`MIGRATION.md`](MIGRATION.md): the Python → POOP recipe book, with every ban, rewrite and type
- [`doc/adr/`](doc/adr/): the decision log, why each of them exists
- [`CONTRIBUTING.md`](CONTRIBUTING.md): dev setup and conventions
- [Issues](https://github.com/cassiobotaro/poop/issues): bugs and ideas
