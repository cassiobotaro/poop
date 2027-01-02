# Migration Recipes — Python → POOP

Quick translations of common Python idioms to POOP source code. [*Banned constructs*](#banned-constructs) lists every forbidden construct and its substitute, and [*Type reference*](#type-reference) lists what each type answers. The decision log, [`doc/adr/`](doc/adr/), records why each rule exists. For end-to-end programs, see [`examples/`](examples).

> Every snippet pair shows the Python form you would normally write and the POOP form the validators and transformers force you to write instead. Snippets are valid as POOP source — primitive literals like `0`, `"hi"`, `True` are wrapped to POOP types by transformers at parse time, so methods like `.at(0)` and `.print()` work directly on Python literals without any manual wrapping.

## Quick reference

A one-line summary of the most common substitutions. The sections below walk through each in context.

| Python | POOP |
|---|---|
| `print(x)` | `x.print()` |
| `if cond:` / `else:` | `cond.if_true(lambda: …)` / `cond.if_false(lambda: …)` |
| `for x in col:` | `col.do(lambda x: …)` |
| `while cond:` | `(lambda: cond).while_true(lambda: …)` |
| `not x` | `x.not_()` |
| `-x`, `+x` | the same, sent as `x.negated()` and `x.positive()` |
| `len(x)` | `x.len()` |
| `x[i]` | `x.at(i)` |
| `x[a:b]` | `x.slice(a, b)` |
| `x and y` | `x.and_(lambda: y)` |
| `x or y` | `x.or_(lambda: y)` |
| `await x` | `x.await_()` |
| `asyncio.run(main())` | `Async.run(obj.main())` |
| `asyncio.create_task(c)` | `Async.create_task(obj.c())` |
| `async with lock:` | `AsyncWith(lambda: lock).do(lambda _: obj.c())` |
| `abs(-5)` | `(-5).abs()` |
| `range(3).start`, `m.pos`, `Color.RED.name` | the same: a Python attribute is an attribute ([ADR 114](doc/adr/0114-a-python-attribute-is-an-attribute.md)) |

> A number literal takes a message in parentheses: `(1).print()`. Python's grammar reads `1.` as the start of a float, so `1.print()` is a syntax error; a string, a list or a name needs none.

## Control flow

### `if` / `else`

```python
# Python
result = handle_admin() if user.is_admin() else handle_guest()
```

```python
# POOP
result = user.is_admin().if_true_if_false(
    lambda: handle_admin(),
    lambda: handle_guest(),
)
```

### Single-branch `if`

```python
# Python
if balance < 0:
    raise ValueError("overdraft")
```

```python
# POOP
(balance < 0).if_true(lambda: ValueError.raise_("overdraft"))
```

### `and` / `or` / `not`

```python
# Python
ok = is_admin and not is_locked or is_owner
```

```python
# POOP
ok = is_admin.and_(lambda: is_locked.not_()).or_(lambda: is_owner)
```

> The `lambda:` wrappers preserve short-circuit semantics — branches are only evaluated if reached.

### What a block may hold

A block is one expression, since it is a `lambda`. A statement written in it is a syntax error, and POOP's hint says which one:

| In a block | Write instead |
|---|---|
| `lambda: return x` | `lambda: x` — a block answers its expression |
| `lambda: pass` | `lambda: None` |
| `lambda: total = total + x` | a message that changes an object: `acc.set_attr("total", acc.total + x)`, `xs.at_put(0, xs.at(0) + x)` |
| `lambda: raise ValueError("no")` | `lambda: ValueError.raise_("no")` |

## Iteration

### `for` loop

```python
# Python
for item in items:
    process(item)
```

```python
# POOP
items.do(lambda item: process(item))
```

### List / set / dict comprehension

```python
# Python
result = [x * 2 for x in xs if x > 0]
```

```python
# POOP
result = list(xs.filter(lambda x: x > 0).map(lambda x: x * 2))
```

> A constructor takes the keywords Python's does: `int("101", base=2)`, `bytes("a", encoding="utf-8")`, `complex(imag=2)`, `enumerate(xs, start=1)` ([ADR 309](doc/adr/0309-a-constructor-takes-the-keywords-python-names.md)).

> `map` and `filter` return lazy iterators. Materialize with `list(...)`, `tuple(...)`, `set(...)`, `bytes(...)`.

### `range` loop

```python
# Python
for i in range(1, 11):
    print(i)
```

```python
# POOP
range(1, 11).do(lambda i: i.print())
```

### `enumerate` / `zip`

```python
# Python
for i, name in enumerate(names):
    ...
for a, b in zip(xs, ys):
    ...
```

```python
# POOP
names.enumerate().do(lambda i, name: ...)
xs.zip(ys).do(lambda a, b: ...)
```

A block whose parameters ask for the parts of a tuple receives them: `d.items().do(lambda k, v: …)` walks a dict's pairs, and `lambda pair: …` still receives the whole tuple. See [ADR 91](doc/adr/0091-a-block-of-n-parameters-receives-the-elements-of-one-n-tuple.md).

### Generators (`yield`)

A method or a block with `yield` in it answers a `generator`, as in Python ([ADR 264](doc/adr/0264-a-generator-is-an-iterator-answering-send-throw-and-close.md)). It is an iterator: it answers `next`, `has_next` and the collection protocol, and Python's `send`, `throw` and `close`.

```python
# Python
class Countdown:
    def __init__(self, n):
        self.n = n

    def __iter__(self):
        yield from range(self.n, 0, -1)


for n in Countdown(3):
    print(n)
```

```python
# POOP
class Countdown:
    def __init__(self, n):
        self.n = n

    def __iter__(self):
        yield from range(self.n, 0, -1)


Countdown(3).iter().do(lambda n: n.print())
```

> A class that defines `__iter__` answers `iter`. A bare `yield` hands out `None`, a `yield` that `next` resumed answers `None`, and a generator's `return` value is the `value` of the `StopIteration` that ends it. A generator that `has_next` has looked ahead in refuses `send` and `throw` until `next` takes that value.

> A `yield` belongs in the method, not in a block sent to `do`, `while_true`, `if_true` or another loop or branch: that block would be a generator of its own that the message never walks. `xs.do(lambda x: (yield x))` is refused; write `yield from xs` or `yield from xs.filter(lambda x: …)` ([ADR 278](doc/adr/0278-a-yield-in-a-block-a-loop-or-branch-runs-is-refused.md), [ADR 291](doc/adr/0291-the-yield-refusal-names-filter.md)).

### Async generators (`async def` with `yield`, `async for`)

```python
# Python
class Ticker:
    async def ticks(self, n):
        for i in range(n):
            yield i

    async def main(self):
        async for tick in self.ticks(3):
            print(tick)
```

```python
# POOP
class Ticker:
    async def ticks(self, n):
        yield 0
        yield 1
        yield 2

    async def main(self):
        self.ticks(3).do(lambda tick: tick.print()).await_()
```

> An `async def` method that yields answers an `async_generator`. `anext()`, `asend(value)`, `athrow(error)` and `aclose()` are Python's, each answering a coroutine to await; `anext("done")` answers `"done"` past the end, where `anext()` raises `StopAsyncIteration`. `do(block)` is `async for`, and so is `Async.for_each(stream, block)`, which walks anything with `__aiter__`, a program's own class included; a coroutine the block answers is awaited before the next value. `yield from` in an `async def` is refused, as Python refuses it. A `yield` in a block sent to a loop is refused (ADR 278): yield from the method itself. See [ADR 267](doc/adr/0267-an-async-method-that-yields-answers-an-async-generator.md).

## Free functions on objects

```python
# Python
n = len(xs)
y = abs(x)
print(x)
text = repr(x)
ok = isinstance(x, MyClass)
total = sum(xs)
biggest = max(xs)
```

```python
# POOP
n = xs.len()
y = x.abs()
x.print()
text = x.repr()
ok = x.is_instance(MyClass)
total = xs.sum()
biggest = xs.max()
```

> Same pattern for `getattr`/`setattr`/`hasattr`/`dir`/`format`/`hash`/`callable`/`ascii` → `x.get_attr(name)`, `x.set_attr(name, val)`, `x.has_attr(name)`, `x.dir()`, `x.format(spec)`, `x.hash()`, `x.callable()`, `x.ascii()`. `id(x)` has no method form: it answered CPython's address, which POOP has no business handing out — use `a.is_identical(b)`, the identity *question* it existed to enable. For `type(x)` use `x.class_name()` — or better, polymorphism instead of type dispatch.

> The names themselves stay yours: a field `id: int = 0`, a parameter `type` or a variable `max` is the program's own, as in Python, and only reading the builtin is refused ([ADR 276](doc/adr/0276-a-name-the-program-binds-is-its-own-even-a-builtin-s.md)).

### First match, with a fallback

```python
# Python
first = next((x for x in xs if p(x)), d)
```

```python
# POOP
first = xs.find(lambda x: p(x), default=d)
```

> Without `default=`, a miss answers `none` — which a matching `none` would too.

## Operators that look procedural

```python
# Python
y = -x
y = ~x
q, r = divmod(a, b)
y = round(x, 2)
```

```python
# POOP
y = -x
y = x.bit_invert()
q, r = a.divmod(b)
y = x.round(2)
```

> Binary operators (`+`, `-`, `*`, `/`, `**`, `==`, `<`, …) stay native ([ADR 27](doc/adr/0027-binary-operators-stay-unary-ones-go-chained-comparison-is-allowed-on-ergonomics.md)). `-x` and `+x` run as written and are sent as `x.negated()` and `x.positive()`, so a class answers them by defining those messages, or `__neg__` and `__pos__` ([ADR 263](doc/adr/0263-an-f-string-is-a-template-sent-format-and-unary-minus-and-plus-are-messages.md)). `~x` is still written `x.bit_invert()`.

> `a.divmod(b)` answers what `divmod(a, b)` answers: `(7).divmod(Decimal("2.5"))` is `(Decimal('2'), Decimal('2.0'))`, and a `Fraction` operand keeps its kind too ([ADR 280](doc/adr/0280-an-int-s-divmod-answers-the-operand-s-kind.md)).

## Subscripting and slicing

```python
# Python
first = xs[0]
window = xs[1:4]
```

```python
# POOP
first = xs.at(0)
window = xs.slice(1, 4)
```

> For reuse across collections, build a value with `slice(start, stop, step=None)` — the transformer rewrites the lowercase builtin into POOP's `Slice`. Pass it to `xs.slice(s)` on any sequence type.

## Membership

```python
# Python
3 in xs
"foo" in s
"key" in d
```

```python
# POOP
xs.includes(3)
s.includes("foo")
d.includes("key")
```

> `d.includes(k)` mirrors Python's `key in d` — checks keys. The views also respond to `.includes(...)` for the other axes: `d.keys().includes(k)`, `d.values().includes(v)`, `d.items().includes((k, v))`.

## Identity (`is`, `is None`)

```python
# Python
x is None
x is not None
x is y
y = f(x) if x is not None else d
```

```python
# POOP
x.is_none()
x.not_none()
x.is_identical(y)
y = x.if_not_none_if_none(lambda x: f(x), lambda: d)
```

> `is` is forbidden by the `no_is` validator. For `None` checks use `.is_none()` / `.not_none()`; for arbitrary identity use `.is_identical(other)` / `.not_identical(other)`. The two-branch form is `if_none_if_not_none(none_block, present_block)` or its twin `if_not_none_if_none`; chaining `.if_not_none(…).if_none(…)` tests the first block's *answer*, not `x`.

## Templates (f-strings, `%` and `str.format`)

Printf-style `%` and `str.format` fill a template as in Python, `{0.name}` and `{0[key]}` included ([ADR 262](doc/adr/0262-printf-style-formatting-and-format-fields-run-as-in-python.md)). An f-string runs as written: each field is sent to `str.format` as a template, so `f"{name} owes {total:.2f}"` runs as `"{} owes ".format(name) + "{:.2f}".format(total)`, and a field is formatted before the next one is evaluated ([ADR 263](doc/adr/0263-an-f-string-is-a-template-sent-format-and-unary-minus-and-plus-are-messages.md), [ADR 299](doc/adr/0299-an-f-string-formats-each-field-before-it-evaluates-the-next.md)). A t-string is still refused.

`%`, `format_map`, `String.Template`, `String.Formatter` and `translate` ask the mapping for each key as they meet it, so a `defaultdict` fills it, a `dict` subclass's `__missing__` answers it, and an object with `__getitem__` or `Os.environ` serves ([ADR 301](doc/adr/0301-a-missing-key-asks-missing-and-a-template-asks-its-mapping.md)).

```python
# Python
f"{name} owes {total:.2f}"
"%s owes %.2f" % (name, total)
"{0.name} owes {1[due]}".format(client, bill)
```

```python
# POOP
f"{name} owes {total:.2f}"
"%s owes %.2f" % (name, total)
"{0.name} owes {1[due]}".format(client, bill)
```

> A field that reaches a name starting with `_`, `{0.__class__}` or `{0._cache}`, is refused, as `obj.__class__` and `obj._cache` are.

## `del`

`del` removes a name or an attribute, as in Python ([ADR 261](doc/adr/0261-del-removes-a-name-or-an-attribute-as-in-python.md)). An entry of a collection is removed with `pop`, since a subscript has no POOP form:

```python
# Python
del self.cache, total
del scores["ann"]
```

```python
# POOP
del self.cache, total
scores.pop("ann")
```

> A name POOP binds, `del Object` or `del Functools`, is refused, as rebinding it is. An attribute that is not there is refused as `C has no attribute 'cache' to remove`.

## Raise / try / except

```python
# Python
try:
    risky()
except ValueError as e:
    handle(e)
```

```python
# POOP
Try(lambda: risky()).except_(ValueError, lambda e: handle(e)).run()
```

> Inside lambdas you cannot `raise` — write `ExcType.raise_("msg")`. `raise_` is a message every exception class answers, so it composes inside blocks.

### Exception groups (`except*`)

```python
# Python
try:
    raise ExceptionGroup("boom", [ValueError("a"), TypeError("b")])
except* ValueError as group:
    print(group.exceptions)
except* TypeError:
    print("a type error")
```

```python
# POOP
Try(
    lambda: ExceptionGroup("boom", [ValueError("a"), TypeError("b")]).raise_()
).except_star(ValueError, lambda group: group.exceptions.print()).except_star(
    TypeError, lambda group: "a type error".print()
).run()
```

> `except_star` splits the group as `except*` does: each handler is handed its part as an `ExceptionGroup`, a lone exception that matches arrives in a group of one, and what no clause took is raised again as a group. A Try cannot mix `except_` and `except_star`, and when several handlers fire it answers the last one's value. A group answers `exceptions`, `split(kind)`, `subgroup(kind)` and `derive(exceptions)`, where `kind` is a class, a tuple of classes or a block handed each member. An uncaught group is reported with its members indented under it. See [ADR 266](doc/adr/0266-exception-groups-are-mirrored-and-try-catches-parts-of-one.md).

An exception no `Try` catches stops the program with a traceback laid out as CPython's: the program's own frames, outermost first, each underlining the send that failed, then POOP's sentence. A block's frame is named `<block>`, and the interpreter's own frames are left out. A chained exception comes first, as in CPython. See [ADR 93](doc/adr/0093-a-run-time-failure-is-reported-as-cpython-s-traceback.md).

```python
class Account(Object):
    def withdraw(self, n):
        return self.check(n)

    def check(self, n):
        return ValueError.raise_("insufficient funds")


Account().withdraw(10)
```

```console
$ poop account.py
Traceback (most recent call last):
  File "account.py", line 9, in <module>
    Account().withdraw(10)
    ~~~~~~~~~~~~~~~~~~^^^^
  File "account.py", line 3, in withdraw
    return self.check(n)
           ~~~~~~~~~~^^^
  File "account.py", line 6, in check
    return ValueError.raise_("insufficient funds")
           ~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^
ValueError: insufficient funds
```

## Context managers (`with`)

```python
# Python
with lock:
    critical_section()
```

```python
# POOP
With(lambda: lock).do(lambda _: critical_section())
```

> `With` takes a *factory lambda*, not the cm directly — entry is deferred until `do()` runs.

## Decorators

A decorator is written as in Python, over a method or a class ([ADR 259](doc/adr/0259-a-decorator-is-any-expression-as-in-python.md)).

```python
# Python
class Thermometer:
    @property
    def celsius(self):
        return self._celsius

    @celsius.setter
    def celsius(self, value):
        self._celsius = value

    @functools.cache
    def slow(self, n):
        return n + 1
```

```python
# POOP
class Thermometer(Object):
    @property
    def celsius(self):
        return self._celsius

    @celsius.setter
    def celsius(self, value):
        self._celsius = value

    @Functools.cache
    def slow(self, n):
        return n + 1
```

> A decorator of the program's own is a block bound to a name: `twice = lambda f: (lambda self: f(self) * 2)` and then `@twice`. `property`, `classmethod` and `staticmethod` are still refused anywhere but a `@`.

## Async methods (`async def` / `await`)

```python
# Python
import asyncio


class Page:
    async def fetch(self, n):
        await asyncio.sleep(0.01)
        return n * 2

    async def main(self):
        return await asyncio.gather(self.fetch(1), self.fetch(2))


print(asyncio.run(Page().main()))
```

```python
# POOP
class Page(Object):
    async def fetch(self, n):
        Async.sleep(0.01).await_()
        return n * 2

    async def main(self):
        return Async.gather(*[1, 2].map(lambda n: self.fetch(n))).await_()


Async.run(Page().main()).repr().print()
```

> `async def` is a method only in a class body. `x.await_()` is rewritten to `await x`, so it is sent only directly inside an async method: a block cannot await, so it answers the coroutine and the method awaits that answer, as in `flag.if_true_if_false(lambda: self.a(), lambda: self.b()).await_()`.

## The `math` module

```python
# Python
import math

print(math.sqrt(2), math.pi, math.factorial(5))
```

```python
# POOP
Math.sqrt(2).print()
Math.pi.print()
Math.factorial(5).print()
```

> `Math` is in scope in every program, with no import. Its constants are attributes, as in Python: `Math.pi`, `Math.e`, `Math.tau`, `Math.inf`, `Math.nan`. Every `math` function is a message of the class, under its name and with its parameters. `import math` is refused with `import is forbidden — math is already in scope as Math, as in Math.sqrt(2)`.

## The `random` module

```python
# Python
import random

random.seed(7)
print(random.randint(1, 6), random.choice(["a", "b"]))
```

```python
# POOP
Random.seed(7)
Random.randint(1, 6).print()
Random.choice(["a", "b"]).print()
```

> `Random` is in scope in every program, with no import. Every documented `random` function is a message of the class, under its name and with its parameters. `Random.Random(seed)` and `Random.SystemRandom()` are generators a program holds, answering the same messages from their own state, as Python's `random.Random` and `random.SystemRandom` do. `import random` is refused with `import is forbidden — random is already in scope as Random, as in Random.randint(1, 6)`.

## The `statistics` module

```python
# Python
import statistics

data = [2, 4, 4, 4, 5, 5, 7, 9]
print(statistics.mean(data), statistics.median(data), statistics.pstdev(data))
fit = statistics.linear_regression([1, 2, 3], [3, 5, 7])
print(fit.slope, fit.intercept)
print(statistics.NormalDist(100, 15).cdf(130))
```

```python
# POOP
data = [2, 4, 4, 4, 5, 5, 7, 9]
Statistics.mean(data).print()
Statistics.median(data).print()
Statistics.pstdev(data).print()
fit = Statistics.linear_regression([1, 2, 3], [3, 5, 7])
fit.slope.print()
fit.intercept.print()
Statistics.NormalDist(100, 15).cdf(130).print()
```

> `Statistics` is in scope in every program, with no import. Every `statistics` function is a message of the class, under its name and with its parameters. `Statistics.NormalDist` and `Statistics.StatisticsError` are the module's two classes. A field is an attribute, as in Python: `fit.slope`, `Statistics.NormalDist(100, 15).mean`. `import statistics` is refused with `import is forbidden — statistics is already in scope as Statistics, as in Statistics.mean([1, 2, 3])`.

## The `json` module

```python
# Python
import json

data = json.loads('{"a": [1, 2]}')
print(data["a"])
print(json.dumps(data, indent=2))
```

```python
# POOP
data = Json.loads('{"a": [1, 2]}')
data.at("a").print()
Json.dumps(data, indent=2).print()
```

> `Json` is in scope in every program, with no import. `json`'s functions are messages of the class, under their names and with their parameters, and `JSONEncoder` and `JSONDecoder` are its attributes. `import json` is refused with `import is forbidden — json is already in scope as Json, as in Json.dumps([1, 2])`.

## The `re` module

```python
# Python
import re

m = re.search(r"(\w+)@(\w+)", "mail me@home")
if m:
    print(m.group(1), re.sub(r"\d", "#", "a1b2", flags=re.I))
```

```python
# POOP
m = Re.search("(\\w+)@(\\w+)", "mail me@home")
m.if_not_none(lambda found: found.group(1).print())
Re.sub("\\d", "#", "a1b2", flags=Re.I).print()
```

> `Re` is in scope in every program, with no import. Its flags are `int` attributes, as in Python: `Re.IGNORECASE`, `Re.I`, `Re.M`, combined with `|`. Every `re` function is a message of the class, under its name and with its parameters; `split`'s `maxsplit` and `sub`'s `count` and `flags` are keyword-only. No match is `none`. `import re` is refused with `import is forbidden — re is already in scope as Re, as in Re.search("a+", "baa")`.

## The `decimal` module

```python
# Python
from decimal import Decimal, DivisionByZero, localcontext

print(Decimal("1.10"))
with localcontext(prec=3):
    print(Decimal(1) / 7)
try:
    Decimal(1) / 0
except DivisionByZero:
    print("infinite")
```

```python
# POOP
Decimal("1.10").print()
With(lambda: Decimal.localcontext(prec=3)).do(lambda ctx: (Decimal(1) / 7).print())
Try(lambda: Decimal(1) / 0).except_(
    Decimal.DivisionByZero, lambda e: "infinite"
).run().print()
```

> `Decimal` is in scope in every program, with no import. It is the type, and its class holds the rest of the module: `Decimal.ROUND_HALF_UP`, `Decimal.getcontext()`, `Decimal.InvalidOperation`. `import decimal` is refused with `import is forbidden — decimal is already in scope as Decimal, as in Decimal("1.10")`.

## The `textwrap` module

```python
# Python
import textwrap

text = "The quick brown fox jumps over the lazy dog."
for line in textwrap.wrap(text, 20):
    print(line)
print(textwrap.fill(text, width=20, initial_indent="* "))
print(textwrap.dedent("    one\n      two"))
wrapper = textwrap.TextWrapper(width=16, max_lines=2)
print(wrapper.fill(text))
print(wrapper.width)
```

```python
# POOP
text = "The quick brown fox jumps over the lazy dog."
Textwrap.wrap(text, 20).do(lambda line: line.print())
Textwrap.fill(text, width=20, initial_indent="* ").print()
Textwrap.dedent("    one\n      two").print()
wrapper = Textwrap.TextWrapper(width=16, max_lines=2)
wrapper.fill(text).print()
wrapper.width.print()
```

> `Textwrap` is in scope in every program, with no import. Every `textwrap` function is a message of the class, under its name and with its parameters, and `Textwrap.TextWrapper` is the module's class. A setting is an attribute, as in Python: `wrapper.width`. `import textwrap` is refused with `import is forbidden — textwrap is already in scope as Textwrap, as in Textwrap.fill("some text", width=40)`.

## The `string` module

```python
# Python
import string

print(string.ascii_lowercase)
print(string.capwords("hello world"))
print(string.Template("$who likes $what").substitute(who="tim", what="tea"))


class Percent(string.Template):
    delimiter = "%"


print(Percent("%who pays").substitute(who="ann"))
```

```python
# POOP
String.ascii_lowercase.print()
String.capwords("hello world").print()
String.Template("$who likes $what").substitute(who="tim", what="tea").print()


class Percent(String.Template):
    delimiter = "%"


Percent("%who pays").substitute(who="ann").print()
```

> `String` is in scope in every program, with no import. It is the `string` module, not the `str` type: `"a".class_name()` is still `str`. Its nine constants are attributes, `capwords` is a message of the class, and `String.Template` and `String.Formatter` are the module's two classes. `import string` is refused with `import is forbidden — string is already in scope as String, as in String.capwords("hello world")`.

## The `fractions` module

```python
# Python
from fractions import Fraction

print(Fraction(3, 4), Fraction(1, 3) + 1, Fraction(355, 113).limit_denominator(10))
```

```python
# POOP
Fraction(3, 4).print()
(Fraction(1, 3) + 1).print()
Fraction(355, 113).limit_denominator(10).print()
```

> `Fraction` is in scope in every program, with no import; it is the whole of `fractions`. `import fractions` is refused with `import is forbidden — fractions is already in scope as Fraction, as in Fraction(3, 4)`.

## The `enum` module

```python
# Python
from enum import Enum, IntEnum, Flag, auto


class Color(Enum):
    RED = auto()
    GREEN = auto()


class Perm(Flag):
    R = 4
    W = 2


print(Color.RED.name, Color.RED.value)
print(Color(2), Color["GREEN"], len(Color))
for color in Color:
    print(color)
print(Perm.R in (Perm.R | Perm.W))
```

```python
# POOP
class Color(Enum):
    RED = auto()
    GREEN = auto()


class Perm(Flag):
    R = 4
    W = 2


Color.RED.name.print()
Color.RED.value.print()
Color(2).print()
Color.at("GREEN").print()
Color.len().print()
Color.do(lambda color: color.print())
(Perm.R | Perm.W).includes(Perm.R).print()
```

> `Enum`, `IntEnum`, `StrEnum`, `Flag`, `IntFlag` and `auto` are in scope in every program, with no import, and an enum is declared as in Python. A member's `name` and `value` are attributes, as in Python. The builtins and operators Python asks an enum with are messages of the class: `Color.len()`, `Color.do(…)`, `Color.at("GREEN")`, `Color.includes(x)`. `import enum` is refused with `import is forbidden — enum is already in scope as Enum, IntEnum, StrEnum, Flag, IntFlag and auto, as in class Color(Enum)`.

## The `heapq` module

```python
# Python
import heapq

heap = [5, 1, 4]
heapq.heapify(heap)
heapq.heappush(heap, 2)
print(heapq.heappop(heap), heapq.nlargest(2, heap))
```

```python
# POOP
heap = [5, 1, 4]
Heapq.heapify(heap)
Heapq.heappush(heap, 2)
Heapq.heappop(heap).print()
Heapq.nlargest(2, heap).print()
```

> `Heapq` is in scope in every program, with no import. Every `heapq` function is a message of the class, under its name and with its parameters. The heap is the program's own `list`, changed in place, as in Python. `import heapq` is refused with `import is forbidden — heapq is already in scope as Heapq, as in Heapq.nsmallest(2, [3, 1, 2])`.

## The `itertools` module

```python
# Python
from itertools import cycle, islice, product

print(*product("ab", [1, 2]))
print(*islice(cycle("xy"), 5))
```

```python
# POOP
list(Itertools.product("ab", [1, 2])).print()
list(Itertools.islice(Itertools.cycle("xy"), 5)).print()
```

> `Itertools` is in scope in every program, with no import. Every `itertools` name is reached through it, under its name and with its parameters, and answers a lazy, one-shot iterator. `import itertools` is refused with `import is forbidden — itertools is already in scope as Itertools, as in Itertools.count(1)`.

## The `bisect` module

```python
# Python
import bisect

xs = [1, 3, 5]
bisect.insort(xs, 4)
print(xs, bisect.bisect_left(xs, 4))
```

```python
# POOP
xs = [1, 3, 5]
Bisect.insort(xs, 4)
xs.print()
Bisect.bisect_left(xs, 4).print()
```

> `Bisect` is in scope in every program, with no import. Every `bisect` function is a message of the class, under its name and with its parameters; `key` is keyword-only, as in Python. Any sequence is searched, and `insort` changes the program's own `list` in place. `import bisect` is refused with `import is forbidden — bisect is already in scope as Bisect, as in Bisect.bisect([1, 3, 5], 4)`.

## The `fnmatch` module

```python
# Python
import fnmatch

names = ["a.py", "b.txt"]
print(fnmatch.filter(names, "*.py"))
print(fnmatch.fnmatch("a.py", "*.py"))
```

```python
# POOP
names = ["a.py", "b.txt"]
Fnmatch.filter(names, "*.py").print()
Fnmatch.fnmatch("a.py", "*.py").print()
```

> `Fnmatch` is in scope in every program, with no import. Every `fnmatch` function is a message of the class, under its name and with its parameters. `import fnmatch` is refused with `import is forbidden — fnmatch is already in scope as Fnmatch, as in Fnmatch.fnmatch("poop.py", "*.py")`.

## The `datetime` module

```python
# Python
from datetime import date, datetime, timedelta, timezone

start = date(2026, 12, 7)
print(start + timedelta(days=30), start.year, start.strftime("%d/%m/%Y"))
print(datetime.now(timezone.utc).date() >= date.min)
```

```python
# POOP
start = Date(2026, 12, 7)
(start + TimeDelta(days=30)).print()
start.year.print()
start.strftime("%d/%m/%Y").print()
(DateTime.now(TimeZone.utc).date() >= Date.min).print()
```

> `Date`, `Time`, `DateTime`, `TimeDelta` and `TimeZone` are `datetime`'s `date`, `time`, `datetime`, `timedelta` and `timezone`, in scope in every program with no import. Calling one builds a value. Every method is a message under its name and with its parameters; a field is an attribute, `start.year`, and so is a class constant, `Date.min`, `TimeZone.utc`. `import datetime` is refused with `import is forbidden — datetime's types are already in scope as Date, Time, DateTime, TimeDelta and TimeZone, as in Date.today()`.

## The `zoneinfo` module

```python
# Python
from datetime import datetime
from zoneinfo import ZoneInfo, available_timezones

sp = ZoneInfo("America/Sao_Paulo")
print(datetime(2018, 1, 15, 12, tzinfo=sp).tzname(), sp.key)
print("Europe/Lisbon" in available_timezones())
```

```python
# POOP
sp = ZoneInfo("America/Sao_Paulo")
DateTime(2018, 1, 15, 12, tzinfo=sp).tzname().print()
sp.key.print()
ZoneInfo.available_timezones().includes("Europe/Lisbon").print()
```

> `ZoneInfo` is `zoneinfo`'s `ZoneInfo`, in scope in every program with no import, and a `tzinfo` wherever a `TimeZone` is one. It also holds the rest of the module: `ZoneInfo.available_timezones()`, `ZoneInfo.reset_tzpath(to)`, `ZoneInfo.TZPATH` and `ZoneInfo.ZoneInfoNotFoundError`. `import zoneinfo` is refused with `import is forbidden — zoneinfo is already in scope as ZoneInfo, as in ZoneInfo("America/Sao_Paulo")`.

## The `time` module

```python
# Python
import time
from datetime import datetime

start = time.perf_counter()
time.sleep(0.1)
print(time.perf_counter() - start >= 0.1)
print(time.strftime("%Y-%m-%d", time.gmtime(0)), time.gmtime(0).tm_year)
print(datetime(2026, 12, 8).timetuple().tm_yday)
```

```python
# POOP
start = Time.perf_counter()
Time.sleep(0.1)
(Time.perf_counter() - start >= 0.1).print()
Time.strftime("%Y-%m-%d", Time.gmtime(0)).print()
Time.gmtime(0).tm_year.print()
DateTime(2026, 12, 8).timetuple().tm_yday.print()
```

> `Time` is `datetime.time` and also holds the `time` module ([ADR 141](doc/adr/0141-time-carries-the-time-module.md)): every function is class-side (`Time.time()`, `Time.monotonic()`, `Time.localtime()`, `Time.mktime(t)`, `Time.get_clock_info("time")`) and every constant a class attribute (`Time.timezone`, `Time.daylight`, `Time.CLOCK_MONOTONIC`). `Time.struct_time` is the type, a `tuple` whose fields `tm_year` … `tm_gmtoff` are attributes. On the class, `strftime` and `tzname` are the module's; on a value, `Time(9, 30).strftime("%H:%M")` and `Time(9, 30).tzname()` are `datetime.time`'s. `Time.strptime` stays `datetime.time`'s. `Time.sleep` blocks; in an async method use `Async.sleep(s).await_()`. `clock_settime`, `clock_settime_ns`, `tzset` and `pthread_getcpuclockid` are left out. `import time` is refused with `import is forbidden — time is already in scope as Time, as in Time.sleep(1)`.

## The `secrets` module

```python
# Python
import secrets

token = secrets.token_hex(16)
print(secrets.token_urlsafe())
print(secrets.choice(["rock", "paper", "scissors"]))
print(secrets.randbelow(100))
print(secrets.compare_digest(token, token))
```

```python
# POOP
token = Secrets.token_hex(16)
Secrets.token_urlsafe().print()
Secrets.choice(["rock", "paper", "scissors"]).print()
Secrets.randbelow(100).print()
Secrets.compare_digest(token, token).print()
```

> `Secrets` is in scope in every program, with no import. Every `secrets` function is a message of the class, under its name and with its parameters, and `Secrets.DEFAULT_ENTROPY` is an `int` attribute. `import secrets` is refused with `import is forbidden — secrets is already in scope as Secrets, as in Secrets.token_hex(16)`.

## The `pathlib` module

```python
# Python
from pathlib import Path

notes = Path("notes") / "today.txt"
notes.parent.mkdir(exist_ok=True)
notes.write_text("one\ntwo\n")
print(notes.suffix, notes.stem)
with notes.open() as f:
    for line in f:
        print(line.strip())
print(sorted(p.name for p in notes.parent.iterdir()))
```

```python
# POOP
notes = Path("notes") / "today.txt"
notes.parent.mkdir(exist_ok=True)
notes.write_text("one\ntwo\n")
notes.suffix.print(end=" ")
notes.stem.print()
With(lambda: notes.open()).do(lambda f: f.do(lambda line: line.strip().print()))
notes.parent.iterdir().map(lambda p: p.name).sorted().print()
```

> `Path` is in scope in every program, with no import, and reaches the disk as Python's does, with no sandbox. Every method of Python's `Path` is a message under its name, and Python's properties are read-only attributes, as in Python: `p.name`, `p.suffix`, `p.parent`. `p.open()` answers a `File`, which `With` closes and which walks its lines as a collection. A failure on the disk is raised as Python's class, without the `[Errno N]` prefix: `FileNotFoundError: No such file or directory: 'nope.txt'`. `import pathlib` is refused with `import is forbidden — pathlib is already in scope as Path, as in Path("data.txt")`.

## The `glob` module

```python
# Python
import glob

print(glob.glob("*.py"))
print(glob.glob("**/*.txt", recursive=True))
```

```python
# POOP
Glob.glob("*.py").print()
Glob.glob("**/*.txt", recursive=True).print()
```

> `Glob` is in scope in every program, with no import, and reads the disk as `Path` does, with no sandbox. Every `glob` function is a message of the class, under its name and with its parameters. `import glob` is refused with `import is forbidden — glob is already in scope as Glob, as in Glob.glob("*.txt")`.

## The `xml.etree.ElementTree` module

```python
# Python
import xml.etree.ElementTree as ET

root = ET.fromstring('<a><b id="1">x</b></a>')
print(root.find("b").get("id"), root[0].text, len(root))
ET.SubElement(root, "c").text = "y"
print(ET.tostring(root, encoding="unicode"))
```

```python
# POOP
root = ElementTree.fromstring('<a><b id="1">x</b></a>')
(root.find("b").get("id"), root.at(0).text, root.len()).print()
ElementTree.SubElement(root, "c").text = "y"
ElementTree.tostring(root, encoding="unicode").print()
```

> `ElementTree` is in scope in every program, with no import, under the name of the module, which Python programs import as `ET`. `root[0]` is `root.at(0)`, `len(root)` is `root.len()`, and `for child in root` is `root.do(...)`. `QName` and the parser and builder classes (`XMLParser`, `TreeBuilder`, `C14NWriterTarget`) are not mirrored, nor `xml.dom.minidom` and `xml.sax`. `import xml.etree.ElementTree` is refused with `import is forbidden — xml.etree.ElementTree is already in scope as ElementTree, as in ElementTree.fromstring("<a/>")`.

## The `collections` module

```python
# Python
from collections import ChainMap, Counter, OrderedDict, defaultdict, deque, namedtuple

c = Counter("banana")
print(c.most_common(1), c["z"])
d = deque([1, 2, 3], maxlen=3)
d.appendleft(0)
print(d)
groups = defaultdict(list)
groups["a"].append(1)
print(groups)
od = OrderedDict(a=1, b=2)
od.move_to_end("a")
print(od)
Point = namedtuple("Point", "x y")
print(Point(1, 2).x)
print(ChainMap({"a": 1}, {"a": 2, "b": 3})["b"])
```

```python
# POOP
c = Counter("banana")
c.most_common(1).print()
c.at("z").print()
d = deque([1, 2, 3], maxlen=3)
d.appendleft(0)
d.repr().print()
groups = defaultdict(list)
groups.at("a").append(1)
groups.print()
od = OrderedDict(a=1, b=2)
od.move_to_end("a")
od.print()
Point = namedtuple("Point", "x y")
Point(1, 2).x.print()
ChainMap({"a": 1}, {"a": 2, "b": 3}).at("b").print()
```

> `Counter`, `deque`, `defaultdict`, `OrderedDict`, `namedtuple` and `ChainMap` are in scope in every program, with no import, under Python's spelling. Each is a collection like `list` and `dict`, so `do`, `map`, `filter`, `sorted` and the rest work on it. What Python reads as an attribute stays one: a named tuple's fields (`p.x`), `d.maxlen`, `d.default_factory`, `cm.maps` and `cm.parents`. `import collections` is refused with `import is forbidden — collections is already in scope as Counter, deque, defaultdict, OrderedDict, namedtuple and ChainMap, as in Counter("abracadabra")`.

## The `email` package

```python
# Python
from email.message import EmailMessage
from email import policy
from email.utils import parseaddr
import email

msg = EmailMessage()
msg["To"] = "bob@example.com"
msg["Subject"] = "Oi"
msg.set_content("Corpo.\n")
back = email.message_from_bytes(msg.as_bytes(), policy=policy.default)
print(back["Subject"], parseaddr(back["To"]))
```

```python
# POOP
msg = Email.message.EmailMessage()
msg.at_put("To", "bob@example.com")
msg.at_put("Subject", "Oi")
msg.set_content("Corpo.\n")
back = Email.message_from_bytes(msg.as_bytes(), policy=Email.policy.default)
(back.at("Subject"), Email.utils.parseaddr(back.at("To"))).print()
```

> `Email` is in scope in every program, with no import. `email.message`, `email.parser`, `email.policy`, `email.utils` and `email.errors` are its attributes. `msg[name]` is `msg.at(name)`, `msg[name] = value` is `msg.at_put(name, value)`, and `del msg[name]` is `msg.pop(name)`, which answers the first value it removes ([ADR 282](doc/adr/0282-an-email-message-answers-pop.md)). `import email`, and every import from it, is refused with `import is forbidden — email is already in scope as Email, as in Email.message_from_string(text)`.

## The `zlib` module

```python
# Python
import zlib

packed = zlib.compress(b"hello " * 10)
print(zlib.decompress(packed), zlib.Z_BEST_COMPRESSION)
```

```python
# POOP
packed = Zlib.compress(b"hello " * 10)
Zlib.decompress(packed).print()
Zlib.Z_BEST_COMPRESSION.print()
```

> `Zlib` is in scope in every program, with no import. Every `zlib` constant is an attribute of the class and every function a message, under its name and with its parameters. `import zlib` is refused with `import is forbidden — zlib is already in scope as Zlib, as in Zlib.compress(b"data")`.


## The `csv` module

```python
# Python
import csv
import io

for row in csv.reader(["name,age", 'Ana,"3"']):
    print(row)
out = io.StringIO()
writer = csv.writer(out, delimiter=";")
writer.writerow(["a", 1])
print(repr(out.getvalue()))
people = csv.DictReader(["name,age", "Ana,30"])
for person in people:
    print(person["age"])
print(people.fieldnames)
```

```python
# POOP
Csv.reader(["name,age", 'Ana,"3"']).do(lambda row: row.repr().print())


class Out(Object):
    def __init__(self):
        self.text = ""

    def write(self, line):
        self.text = self.text + line


out = Out()
writer = Csv.writer(out, delimiter=";")
writer.writerow(["a", 1])
out.text.repr().print()
people = Csv.DictReader(["name,age", "Ana,30"])
people.do(lambda person: person.at("age").print())
people.fieldnames.repr().print()
```

> `Csv` is in scope in every program, with no import. Every `csv` function is a message of the class, under its name and with its parameters, its constants are attributes (`Csv.QUOTE_ALL`), and `DictReader`, `DictWriter`, `Sniffer`, `Dialect`, `excel`, `excel_tab`, `unix_dialect` and `Error` are on it. A reader reads any collection of `str` lines and a writer writes to anything that answers `write`, a file or an object of the program's own class. `import csv` is refused with `import is forbidden — csv is already in scope as Csv, as in Csv.reader(["a,b", "1,2"])`.


## The `dataclasses` module

```python
# Python
from dataclasses import dataclass, replace, astuple


@dataclass(frozen=True)
class Point:
    x: int
    y: int = 0


p = Point(1)
print(p, replace(p, y=2), astuple(p))
```

```python
# POOP
@dataclass(frozen=True)
class Point(Object):
    x: int
    y: int = 0


p = Point(1)
p.print()
Dataclasses.replace(p, y=2).print()
Dataclasses.astuple(p).repr().print()
```

> `dataclass`, `field`, `KW_ONLY`, `InitVar` and `Dataclasses` are in scope in every program, with no import. `@dataclass` is the one decorator a class takes, bare or called with its options. A field is an attribute, `p.x`. `import dataclasses` is refused with `import is forbidden — dataclasses is already in scope as dataclass, field, KW_ONLY, InitVar and Dataclasses, as in @dataclass over class Point(Object)`.

> A field may carry any name, `name`, `superclass` and `print` included: a class attribute under a name every class answers is the class's own value, as in Python ([ADR 277](doc/adr/0277-a-value-a-program-s-class-holds-is-read-before-the-class-side.md)).

## `types.SimpleNamespace`

```python
# Python
from types import SimpleNamespace

point = SimpleNamespace(x=1, y=2)
point.x += 10
print(point, point.x)
print(point == SimpleNamespace({"x": 11, "y": 2}))
```

```python
# POOP
point = SimpleNamespace(x=1, y=2)
point.x += 10
(point, point.x).print()
(point == SimpleNamespace({"x": 11, "y": 2})).print()
```

> `SimpleNamespace` is in scope in every program, with no import. The other names of `types` are the classes of the interpreter's own objects, which POOP does not show. `import types` is refused with `import is forbidden — types.SimpleNamespace is already in scope as SimpleNamespace, as in SimpleNamespace(x=1)`.

## Ending the program: `exit()` and `quit()`

```python
# Python
if balance < 0:
    exit(2)
```

```python
# POOP
(balance < 0).if_true(lambda: exit(2))
```

> `exit` and `quit` are Python's: called, each raises `SystemExit` with the code it is handed, and an uncaught `SystemExit` ends the program with that status, `0` for none and `1` after printing anything that is not an `int`. `SystemExit` sits outside `Exception`, as in Python, so `except_(Exception, h)` does not stop an exit and `except_(SystemExit, lambda e: e.code.print())` does. Printed, `exit` says `Use exit() or Ctrl-D (i.e. EOF) to exit`. At the REPL, `exit()` leaves the session. See [ADR 219](doc/adr/0219-exit-and-quit-end-the-program-as-python-s-do.md).

```python
# Python
try:
    work()
except KeyboardInterrupt:
    print("stopped")
```

```python
# POOP
Try(lambda: work()).except_(KeyboardInterrupt, lambda e: "stopped".print()).run()
```

> Ctrl-C raises `KeyboardInterrupt`, outside `Exception` as in Python, so `except_(Exception, h)` does not stop it and `except_(KeyboardInterrupt, h)` does. Uncaught, it is reported with its traceback, ending in `KeyboardInterrupt`, and `poop` exits 130, the status a shell reads for a program Ctrl-C stopped. See [ADR 236](doc/adr/0236-keyboardinterrupt-is-mirrored-and-reported.md). Any other exception outside `Exception`, such as a program's own `class Stop(BaseException)`, is reported as every failure is, and `poop` exits 4 ([ADR 298](doc/adr/0298-an-uncaught-exception-outside-exception-is-reported-as-any-failure-is.md)).

> `ReferenceError` is mirrored under `Exception`, as in Python: a `Weakref.proxy` whose object is gone raises it. See [ADR 258](doc/adr/0258-weakref-mirrors-python-s-weakref-module.md).

> `ImportError`, with `ModuleNotFoundError` and `ImportCycleError` under it, `MemoryError` and `BufferError` are mirrored under `Exception`, as in Python. `Pickle.loads` raises `ModuleNotFoundError` for data naming a module that is gone, an allocation too large raises `MemoryError`, and writing past the end of an `Io.BytesIO` that `getbuffer` still views raises `BufferError`; `except_` names each, and a caught `ImportError` answers `msg`, `name`, `path` and `name_from`. See [ADR 238](doc/adr/0238-import-memory-and-buffer-errors-are-mirrored.md).

> `BaseException` is mirrored as the root of every exception, as in Python, so `except_(BaseException, h)` catches what `except_(Exception, h)` lets through, `exit()` and Ctrl-C included. `UnboundLocalError`, which reading a method's local before its assignment raises, is mirrored under `NameError`, and `IOError` and `EnvironmentError` name `OSError`, as they do in Python. `GeneratorExit`, `SystemError` and `FloatingPointError` are not mirrored. See [ADR 294](doc/adr/0294-baseexception-and-unboundlocalerror-are-mirrored-and-ioerror-names-oserror.md).

## The `argparse` module

```python
# Python
import argparse

parser = argparse.ArgumentParser(description="Greets people.")
parser.add_argument("name")
parser.add_argument("-n", "--times", type=int, default=1)
args = parser.parse_args()
print(args.name, args.times)
```

```python
# POOP
parser = Argparse.ArgumentParser(description="Greets people.")
parser.add_argument("name")
parser.add_argument("-n", "--times", type=int, default=1)
args = parser.parse_args()
args.name.print()
args.times.print()
```

> `Argparse` is in scope in every program, with no import. `poop app.py a b` hands the program `a b`, as `python3 app.py a b` does, and `parse_args()` reads them; an option `poop` also has (`-c`, `--version`, `--help`, `--format`) goes after `--`. A usage error and `--help` end the program with status 2 and 0, by raising `SystemExit`, as Python's do. `import argparse` is refused with `import is forbidden — argparse is already in scope as Argparse, as in Argparse.ArgumentParser(prog="app")`.

## The `logging` module

```python
# Python
import logging

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("app")
log.info("starting with %d workers", 4)
```

```python
# POOP
Logging.basicConfig(level=Logging.INFO)
log = Logging.getLogger("app")
log.info("starting with %d workers", 4)
```

> `Logging` is in scope in every program, with no import. Its functions are messages of the class, its levels and its classes are attributes, and a program subclasses `Logging.Handler`, `Logging.Formatter` or `Logging.Filter` as in Python. `import logging` is refused with `import is forbidden — logging is already in scope as Logging, as in Logging.getLogger("app")`.

## The `base64` module

```python
# Python
import base64

token = base64.urlsafe_b64encode(b"hi", padded=False)
print(base64.urlsafe_b64decode(token))
```

```python
# POOP
token = Base64.urlsafe_b64encode(b"hi", padded=False)
Base64.urlsafe_b64decode(token).print()
```

> `Base64` is in scope in every program, with no import. Every `base64` function is a message of the class, under its name and with its parameters, and answers a `bytes`. `import base64` is refused with `import is forbidden — base64 is already in scope as Base64, as in Base64.b64encode(b"hi")`.

## The `hashlib` module

```python
# Python
import hashlib

h = hashlib.sha256("poop".encode())
h.update(b" & more")
print(h.hexdigest(), h.digest_size)
```

```python
# POOP
h = Hashlib.sha256("poop".encode())
h.update(b" & more")
h.hexdigest().print()
h.digest_size.print()
```

> `Hashlib` is in scope in every program, with no import. Every `hashlib` constructor and function is a message of the class, under its name and with its parameters, and a hash object answers Python's methods; its data attributes are read-only attributes, as `h.digest_size`. `import hashlib` is refused with `import is forbidden — hashlib is already in scope as Hashlib, as in Hashlib.sha256(b"poop")`.

## The `hmac` module

```python
# Python
import hashlib
import hmac

h = hmac.new(b"secret", b"poop", hashlib.sha256)
h.update(b" & more")
print(h.hexdigest())
print(hmac.compare_digest(h.digest(), h.copy().digest()))
```

```python
# POOP
h = Hmac.new(b"secret", b"poop", Hashlib.sha256)
h.update(b" & more")
h.hexdigest().print()
Hmac.compare_digest(h.digest(), h.copy().digest()).print()
```

> `Hmac` is in scope in every program, with no import. Every `hmac` function is a message of the class, under its name and with its parameters, and an `HMAC` answers Python's methods; its data attributes are read-only attributes, as `h.digest_size`. The digest is a `str` or one of `Hashlib`'s constructors. `import hmac` is refused with `import is forbidden — hmac is already in scope as Hmac, as in Hmac.new(b"key", b"msg", "sha256")`.

## The `uuid` module

```python
# Python
import uuid

key = uuid.uuid5(uuid.NAMESPACE_DNS, "python.org")
print(key, key.version, uuid.UUID(key.hex) == key)
```

```python
# POOP
key = Uuid.uuid5(Uuid.NAMESPACE_DNS, "python.org")
key.print()
key.version.print()
(Uuid.UUID(key.hex) == key).print()
```

> `Uuid` is in scope in every program, with no import. `uuid1`, `uuid3`, `uuid4`, `uuid5`, `uuid6`, `uuid7`, `uuid8` and `getnode` are messages of the class, its constants are attributes, and a `UUID`'s fields are read-only attributes, as `key.version`. `uuid1`, `uuid6` and `getnode` read the host's hardware address, as Python's do. `import uuid` is refused with `import is forbidden — uuid is already in scope as Uuid, as in Uuid.uuid4()`.

## The `gzip` module

```python
# Python
import gzip

with gzip.open("notes.txt.gz", "wt") as f:
    f.write("hello\n")
with gzip.open("notes.txt.gz", "rt") as f:
    print(f.read())
print(gzip.decompress(gzip.compress(b"data")))
```

```python
# POOP
With(lambda: Gzip.open("notes.txt.gz", "wt")).do(lambda f: f.write("hello\n"))
With(lambda: Gzip.open("notes.txt.gz", "rt")).do(lambda f: f.read().print())
Gzip.decompress(Gzip.compress(b"data")).print()
```

> `Gzip` is in scope in every program, with no import. `Gzip.open` takes a `str`, a `Path` or an open binary `File`, and answers a `File`, which `With` closes. `import gzip` is refused with `import is forbidden — gzip is already in scope as Gzip, as in Gzip.compress(b"data")`.


## The `tomllib` module

```python
# Python
import tomllib

config = tomllib.loads('name = "poop"\nversion = 1')
print(config["name"])
with open("app.toml", "rb") as f:
    print(tomllib.load(f)["debug"])
```

```python
# POOP
config = Tomllib.loads('name = "poop"\nversion = 1')
config.at("name").print()
With(lambda: Path("app.toml").open("rb")).do(
    lambda f: Tomllib.load(f).at("debug").print()
)
```

> `Tomllib` is in scope in every program, with no import. `Tomllib.load` takes a `File` opened in binary mode, as `tomllib.load` does. `import tomllib` is refused with `import is forbidden — tomllib is already in scope as Tomllib, as in Tomllib.loads('a = 1')`.


## The `operator` module

```python
# Python
import operator
from functools import reduce

xs = [("b", 2), ("a", 1)]
print(sorted(xs, key=operator.itemgetter(1)))
print(reduce(operator.add, [1, 2, 3], 0))
```

```python
# POOP
xs = [("b", 2), ("a", 1)]
xs.sorted(key=Operator.itemgetter(1)).print()
[1, 2, 3].reduce(0, Operator.add).print()
```

> `Operator` is in scope in every program, with no import. Every name in `operator.__all__` is reachable on it, with its parameters; `attrgetter`, `itemgetter` and `methodcaller` are classes, as in Python. A function whose operator POOP replaced sends the message that replaced it: `Operator.neg(x)` is `x.negated()`, `Operator.getitem(xs, 0)` is `xs.at(0)`. `import operator` is refused with `import is forbidden — operator is already in scope as Operator, as in Operator.add(1, 2)`.

## The `functools` module

```python
# Python
from functools import cache, partial, reduce, singledispatch


@cache
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


@singledispatch
def describe(x):
    return "something"


@describe.register
def _(x: int):
    return "an int"


print(
    reduce(lambda a, b: a * b, [1, 2, 3, 4]), partial(pow, 2)(10), fib(80), describe(1)
)
```

```python
# POOP
fib = Functools.cache(
    lambda n: (n < 2).if_true_if_false(lambda: n, lambda: fib(n - 1) + fib(n - 2))
)
describe = Functools.singledispatch(lambda x: "something")
describe.register(int, lambda x: "an int")
Functools.reduce(lambda a, b: a * b, [1, 2, 3, 4]).print()
Functools.partial(lambda a, b: a**b, 2)(10).print()
fib(80).print()
describe(1).print()
```

> `Functools` is in scope in every program, with no import. `reduce`, `cmp_to_key`, `cache`, `lru_cache` and `singledispatch` are messages of the class, and `partial` and `Placeholder` are attributes, as in Python. Each decorator is written with `@`, as `@Functools.cache` over a method, or called on a block. `cached_property`, `partialmethod`, `singledispatchmethod` and `total_ordering` work in a class body, and `wraps` and `update_wrapper` on a block. `register` takes the class and the block, or, as `@show.register` over `def show_int(self, x: int)`, reads the class off the first annotated parameter, as Python's does. `import functools` is refused with `import is forbidden — functools is already in scope as Functools, as in Functools.reduce(lambda a, b: a + b, [1, 2, 3])`.

## The `sqlite3` module

```python
# Python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE t (name TEXT)")
with conn:
    conn.execute("INSERT INTO t VALUES (?)", ("ana",))
conn.row_factory = sqlite3.Row
for row in conn.execute("SELECT * FROM t"):
    print(row["name"])
```

```python
# POOP
conn = Sqlite3.connect(":memory:")
conn.execute("CREATE TABLE t (name TEXT)")
With(lambda: conn).do(lambda c: c.execute("INSERT INTO t VALUES (?)", ("ana",)))
conn.row_factory = Sqlite3.Row
conn.execute("SELECT * FROM t").do(lambda row: row.at("name").print())
```

> `Sqlite3` is in scope in every program, with no import, and opens a database file as `Path` reaches the disk, with no sandbox. Every documented name of `sqlite3` is on it but `PrepareProtocol`, `load_extension` and `connect`'s `factory`. `import sqlite3` is refused with `import is forbidden — sqlite3 is already in scope as Sqlite3, as in Sqlite3.connect(":memory:")`.

## The `html` module

```python
# Python
import html

print(html.escape("<b>Tom & Jerry</b>"))
print(html.escape("it's", quote=False))
print(html.unescape("&lt;b&gt;"))
```

```python
# POOP
Html.escape("<b>Tom & Jerry</b>").print()
Html.escape("it's", quote=False).print()
Html.unescape("&lt;b&gt;").print()
```

> `Html` is in scope in every program, with no import. `escape` and `unescape` are messages of the class, under their names and with their parameters. `html.parser` and `html.entities` are `Html.parser` and `Html.entities`. `import html` is refused with `import is forbidden — html is already in scope as Html, as in Html.escape("<b>")`.

## The `shlex` module

```python
# Python
import shlex

print(shlex.split("cp 'my file.txt' backup/"))
print(shlex.quote("my file"))
print(shlex.join(["ls", "-l", "my dir"]))
```

```python
# POOP
Shlex.split("cp 'my file.txt' backup/").repr().print()
Shlex.quote("my file").print()
Shlex.join(["ls", "-l", "my dir"]).print()
```

> `Shlex` is in scope in every program, with no import. `split`, `quote` and `join` are messages of the class, under their names and with their parameters. The `shlex.shlex` lexer class has no POOP form. `import shlex` is refused with `import is forbidden — shlex is already in scope as Shlex, as in Shlex.split("cp 'my file' dest")`.

## The `graphlib` module

```python
# Python
from graphlib import TopologicalSorter, CycleError

ts = TopologicalSorter({"test": ["build"]})
ts.add("deploy", "test", "build")
print(list(ts.static_order()))
try:
    TopologicalSorter({"a": ["b"], "b": ["a"]}).prepare()
except CycleError as err:
    print(err.args[1])
```

```python
# POOP
ts = Graphlib.TopologicalSorter({"test": ["build"]})
ts.add("deploy", "test", "build")
list(ts.static_order()).repr().print()
Try(lambda: Graphlib.TopologicalSorter({"a": ["b"], "b": ["a"]}).prepare()).except_(
    Graphlib.CycleError, lambda e: e.args.at(1).repr().print()
).run()
```

> `Graphlib` is in scope in every program, with no import. `TopologicalSorter` and `CycleError` are attributes of it, as in Python's module. A node is the POOP object the program gave. A `CycleError`'s `args.at(1)` is the cycle, as in Python, and its message names it too. `import graphlib` is refused with `import is forbidden — graphlib is already in scope as Graphlib, as in Graphlib.TopologicalSorter({"b": ["a"]})`.

## The `pprint` module

```python
# Python
import pprint

data = {"b": [1, 2, 3] * 10, "a": {"nested": True}}
pprint.pprint(data, width=40)
pprint.pp(data, compact=True)
text = pprint.pformat(data, depth=1)
printer = pprint.PrettyPrinter(indent=4)
printer.pprint(data)
```

```python
# POOP
data = {"b": [1, 2, 3] * 10, "a": {"nested": True}}
Pprint.pprint(data, width=40)
Pprint.pp(data, compact=True)
text = Pprint.pformat(data, depth=1)
printer = Pprint.PrettyPrinter(indent=4)
printer.pprint(data)
```

> `Pprint` is in scope in every program, with no import. Every `pprint` function is a message of the class, under its name and with its parameters, and `PrettyPrinter` is an attribute. Each element is shown as `x.repr()` shows it. It prints to the console only, so `stream` must be absent. `import pprint` is refused with `import is forbidden — pprint is already in scope as Pprint, as in Pprint.pprint(data, width=40)`.

## The `http` module

```python
# Python
from http import HTTPMethod, HTTPStatus

print(HTTPStatus(404).phrase)
print(HTTPStatus.OK.is_success, HTTPMethod.GET)
```

```python
# POOP
HTTPStatus(404).phrase.print()
(HTTPStatus.OK.is_success, HTTPMethod.GET).print()
```

> `HTTPStatus` and `HTTPMethod` are in scope in every program, with no import, under Python's spelling. They are enums like any `IntEnum` and `StrEnum`, with every member Python's has; `phrase`, `description` and the five `is_*` checks are attributes, as in Python. `import http` is refused with `import is forbidden — http is already in scope as HTTPStatus and HTTPMethod, as in HTTPStatus.NOT_FOUND`.

## The `colorsys` module

```python
# Python
import colorsys

h, s, v = colorsys.rgb_to_hsv(1.0, 0.5, 0.0)
print(h * 360, colorsys.hsv_to_rgb(h, s, v * 0.5))
```

```python
# POOP
h, s, v = Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)
(h * 360).print()
Colorsys.hsv_to_rgb(h, s, v * 0.5).print()
```

> `Colorsys` is in scope in every program, with no import. Every function in `colorsys.__all__` is a message of the class, under its name and with its parameters, and answers a `tuple`. `import colorsys` is refused with `import is forbidden — colorsys is already in scope as Colorsys, as in Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)`.

## The `calendar` module

```python
# Python
import calendar

print(calendar.isleap(2028), calendar.month_name[calendar.FEBRUARY])
cal = calendar.TextCalendar(calendar.SUNDAY)
cal.firstweekday = calendar.MONDAY
print(cal.formatmonth(2026, 2))
```

```python
# POOP
Calendar.isleap(2028).print()
Calendar.month_name.at(Calendar.FEBRUARY).print()
cal = Calendar.TextCalendar(Calendar.SUNDAY)
cal.firstweekday = Calendar.MONDAY
cal.formatmonth(2026, 2).print()
```

> `Calendar` is in scope in every program, with no import. Every function in `calendar.__all__` is a message of the class, under its name and with its parameters; its constants, `Day` and `Month`, its two exceptions and its calendar classes are attributes. A calendar object's `firstweekday` is an attribute, read and assigned as in Python. `import calendar` is refused with `import is forbidden — calendar is already in scope as Calendar, as in Calendar.isleap(2028)`.

## The `unicodedata` module

```python
# Python
import unicodedata

cafe = "café"
print(unicodedata.normalize("NFC", cafe) == "café", unicodedata.name("é"))
```

```python
# POOP
cafe = "café"
(Unicodedata.normalize("NFC", cafe) == "café").print()
Unicodedata.name("é").print()
```

> `Unicodedata` is in scope in every program, with no import. Every `unicodedata` function is a message of the class, under its name and with its parameters; `unidata_version`, `ucd_3_2_0` and `UCD` are attributes. `Unicodedata.name("é")` is `unicodedata.name`, and `Unicodedata.name()`, with no argument, answers the class's name, as every class does. `import unicodedata` is refused with `import is forbidden — unicodedata is already in scope as Unicodedata, as in Unicodedata.name("é")`.

## The `difflib` module

```python
# Python
import difflib

print(difflib.get_close_matches("appel", ["ape", "apple", "peach"]))
sm = difflib.SequenceMatcher(None, "abcd", "bcde")
match = sm.find_longest_match()
print(sm.ratio(), match.a, match.size)
```

```python
# POOP
Difflib.get_close_matches("appel", ["ape", "apple", "peach"]).print()
sm = Difflib.SequenceMatcher(None, "abcd", "bcde")
match = sm.find_longest_match()
(sm.ratio(), match.a, match.size).print()
```

> `Difflib` is in scope in every program, with no import. Every `difflib` function is a message of the class, under its name and with its parameters, and `SequenceMatcher`, `Differ`, `HtmlDiff` and `Match` are attributes. A junk filter is a block, and a function Python answers as a generator answers a one-shot iterator. A `SequenceMatcher`'s data attributes are read-only: `set_seqs` changes its sequences. `import difflib` is refused with `import is forbidden — difflib is already in scope as Difflib, as in Difflib.get_close_matches("appel", ["apple", "ape"])`.

## The `urllib.parse` module

```python
# Python
from urllib.parse import parse_qs, urlencode, urlsplit

url = urlsplit("https://x.org/a?b=1")
print(url.hostname)
print(parse_qs(url.query))
print(urlencode({"q": "a b"}))
```

```python
# POOP
url = Urllib.parse.urlsplit("https://x.org/a?b=1")
url.hostname.print()
Urllib.parse.parse_qs(url.query).print()
Urllib.parse.urlencode({"q": "a b"}).print()
```

> `Urllib` is in scope in every program, with no import, and `Urllib.parse` is `urllib.parse`. Every name in `urllib.parse.__all__` is a message or an attribute of `Urllib.parse`, under its name and with its parameters. A result's fields, `username`, `password`, `hostname` and `port` are attributes, as in Python, and `_replace` is `replace`, as on every named tuple. `import urllib` and `from urllib.parse import ...` are refused with `import is forbidden — urllib is already in scope as Urllib, as in Urllib.parse.quote("a b")`.

## The `struct` module

```python
# Python
import struct

header = struct.Struct(">IH")
data = header.pack(1, 2)
print(header.unpack(data), header.size)
print(struct.unpack("<h", b"\xff\xff"))
buf = bytearray(4)
struct.pack_into("<H", buf, 2, 7)
print(buf)
```

```python
# POOP
header = Struct(">IH")
data = header.pack(1, 2)
header.unpack(data).repr().print(end=" ")
header.size.print()
Struct.unpack("<h", b"\xff\xff").repr().print()
buf = bytearray(4)
Struct.pack_into("<H", buf, 2, 7)
buf.print()
```

> `Struct` is in scope in every program, with no import. It is Python's `struct.Struct`, and its class side is the `struct` module: `Struct.pack(">I", 1)` is `struct.pack(">I", 1)`, and `Struct(">I").pack(1)` answers the same `bytes`. `size` is a read-only attribute, and `struct.error` is `Struct.error`. `import struct` is refused with `import is forbidden — struct is already in scope as Struct, as in Struct.pack(">I", 1)`.

## The `array` module

```python
# Python
from array import array

samples = array("h", [3, 1, 2])
samples.append(4)
print(samples, sum(samples), samples.itemsize)
print(samples[1], samples.tobytes())
doubles = array("d")
doubles.frombytes(array("d", [0.5]).tobytes())
print(doubles.tolist())
```

```python
# POOP
samples = Array("h", [3, 1, 2])
samples.append(4)
samples.print(end=" ")
samples.sum().print(end=" ")
samples.itemsize.print()
samples.at(1).print(end=" ")
samples.tobytes().print()
doubles = Array("d")
doubles.frombytes(Array("d", [0.5]).tobytes())
doubles.tolist().repr().print()
```

> `Array` is in scope in every program, with no import. It is Python's `array.array`, printed as Python prints it, `array('h', [3, 1, 2, 4])`, and its class holds the rest of the `array` module: `Array.typecodes` and `Array.ArrayType`. Every method of Python's array is a message under its name, `typecode` and `itemsize` are read-only attributes, and an array answers every collection message a `list` answers. `import array` is refused with `import is forbidden — array is already in scope as Array, as in Array("i", [1, 2])`.

## The `urllib.request` module

```python
# Python
from urllib.request import Request, urlopen

with urlopen(Request("data:,hello", headers={"User-Agent": "poop"})) as r:
    print(r.read())
try:
    urlopen("nope")
except ValueError as e:
    print(e)
```

```python
# POOP
request = Urllib.request.Request("data:,hello", headers={"User-Agent": "poop"})
With(lambda: Urllib.request.urlopen(request)).do(lambda r: r.read().print())
Try(lambda: Urllib.request.urlopen("nope")).except_(
    ValueError, lambda e: e.message().print()
).run()
```

> `Urllib.request`, `Urllib.error` and `Urllib.robotparser` reach the network with no sandbox, as Python's do. `urlopen` answers a response that `With` closes and that reads `bytes`; its `status`, `reason`, `headers` and `url` are attributes. An `HTTPError` caught by a handler is a response too. An opener of `build_opener` asks the handlers a program extends ([ADR 364](doc/adr/0364-urllib-request-holds-openers-a-program-extends.md)).

## The `http.client` and `http.cookies` modules

```python
# Python
import http.client
from http.cookies import SimpleCookie

conn = http.client.HTTPConnection("example.com", timeout=5)
conn.request("GET", "/", headers={"Accept": "text/html"})
print(conn.getresponse().status)
jar = SimpleCookie("a=1")
jar["a"]["path"] = "/"
print(jar.output())
```

```python
# POOP
conn = Http.client.HTTPConnection("example.com", timeout=5)
conn.request("GET", "/", headers={"Accept": "text/html"})
conn.getresponse().status.print()
jar = Http.cookies.SimpleCookie("a=1")
jar.at("a").at_put("path", "/")
jar.output().print()
```

> `Http` is in scope in every program, with no import, beside `HTTPStatus` and `HTTPMethod`. `Http.client` and `Http.cookies` are `http.client` and `http.cookies`: their classes and constants are attributes, and their methods are messages under their names and with their parameters. A connection reaches the network with no sandbox. `import http.client` is refused with `import is forbidden — http is already in scope as Http, HTTPStatus and HTTPMethod, as in Http.client.HTTPConnection("example.com")`.

## The `http.server` module

```python
# Python
from http.server import BaseHTTPRequestHandler, HTTPServer


class Hello(BaseHTTPRequestHandler):
    server_version = "Hello/1"

    def do_GET(self):
        body = f"hello from {self.path}".encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


HTTPServer(("127.0.0.1", 8000), Hello).serve_forever()
```

```python
# POOP
class Hello(Http.server.BaseHTTPRequestHandler):
    server_version = "Hello/1"

    def do_GET(self):
        body = ("hello from " + self.path).encode()
        self.send_response(200)
        self.send_header("Content-Length", body.len())
        self.end_headers()
        self.wfile.write(body)


Http.server.HTTPServer(("127.0.0.1", 8000), Hello).serve_forever()
```

> A handler is a program's subclass of `Http.server.BaseHTTPRequestHandler` or `SimpleHTTPRequestHandler`, as in Python. The server builds an instance per request; `path`, `command`, `headers`, `rfile` and `wfile` are its attributes, and the class attributes Python reads, `server_version` and `protocol_version` among them, are read off the program's class. `SimpleHTTPRequestHandler` serves its class attribute `directory`, the working directory by default. `HTTPSServer` and `ThreadingHTTPSServer` take the server's certificate as `certfile`, as Python's do.

## The `cmath` module

```python
# Python
import cmath

print(cmath.sqrt(-4))
print(cmath.phase(1j), cmath.polar(1j))
```

```python
# POOP
Cmath.sqrt(-4).print()
Cmath.phase(1j).print()
Cmath.polar(1j).repr().print()
```

> `Cmath` is in scope in every program, with no import. Its constants are attributes, `Cmath.pi`, `Cmath.infj`, and its functions are messages of the class, under their names and with their parameters. `import cmath` is refused with `import is forbidden — cmath is already in scope as Cmath, as in Cmath.sqrt(-1)`.

## The `copy` module

```python
# Python
import copy

deep = copy.deepcopy(board)
moved = copy.replace(point, x=3)
```

```python
# POOP
deep = Copy.deepcopy(board)
moved = Copy.replace(point, x=3)
```

> `Copy` is in scope in every program, with no import. `copy`, `deepcopy` and `replace` are messages of the class, under their names, and `Copy.Error` is `copy.Error`. `import copy` is refused with `import is forbidden — copy is already in scope as Copy, as in Copy.deepcopy(xs)`.

## The `binascii` module

```python
# Python
import binascii

print(binascii.hexlify(b"poop", ":"))
print(binascii.unhexlify("706f6f70"), binascii.crc32(b"poop"))
```

```python
# POOP
Binascii.hexlify(b"poop", ":").print()
Binascii.unhexlify("706f6f70").print()
Binascii.crc32(b"poop").print()
```

> `Binascii` is in scope in every program, with no import. Its alphabets are attributes, its functions are messages of the class, under their names and with their parameters, and `Binascii.Error` is the `binascii.Error` a malformed encoding raises, a `ValueError`. `import binascii` is refused with `import is forbidden — binascii is already in scope as Binascii, as in Binascii.hexlify(b"hi")`.

## The `mimetypes` module

```python
# Python
import mimetypes

kind, encoding = mimetypes.guess_type("report.tar.gz")
print(kind, encoding, mimetypes.guess_extension("text/html"))
```

```python
# POOP
kind, encoding = Mimetypes.guess_type("report.tar.gz")
kind.print()
encoding.print()
Mimetypes.guess_extension("text/html").print()
```

> `Mimetypes` is in scope in every program, with no import. Its functions are messages of the class, under their names and with their parameters. The `MimeTypes` class and the module's tables have no POOP form. `import mimetypes` is refused with `import is forbidden — mimetypes is already in scope as Mimetypes, as in Mimetypes.guess_type("page.html")`.

## The `bz2` module

```python
# Python
import bz2

packed = bz2.compress(b"poop " * 100)
with bz2.open("notes.txt.bz2", "rt") as f:
    print(f.read())
```

```python
# POOP
packed = Bz2.compress(b"poop " * 100)
With(lambda: Bz2.open("notes.txt.bz2", "rt")).do(lambda f: f.read().print())
```

> `Bz2` is in scope in every program, with no import. `compress`, `decompress` and `open` are messages of the class, under their names and with their parameters, and `BZ2Compressor` and `BZ2Decompressor` are its attributes. `import bz2` is refused with `import is forbidden — bz2 is already in scope as Bz2, as in Bz2.compress(b"data")`.

## The `lzma` module

```python
# Python
import lzma

packed = lzma.compress(b"poop " * 100, preset=9)
with lzma.open("notes.txt.xz", "rt") as f:
    print(f.read())
```

```python
# POOP
packed = Lzma.compress(b"poop " * 100, preset=9)
With(lambda: Lzma.open("notes.txt.xz", "rt")).do(lambda f: f.read().print())
```

> `Lzma` is in scope in every program, with no import. Its constants are attributes, `compress`, `decompress`, `open` and `is_check_supported` are messages of the class, under their names and with their parameters, and `LZMACompressor`, `LZMADecompressor` and `LZMAError` are its attributes. `import lzma` is refused with `import is forbidden — lzma is already in scope as Lzma, as in Lzma.compress(b"data")`.

## The `tempfile` module

```python
# Python
import tempfile

with tempfile.TemporaryDirectory() as name:
    (Path(name) / "a.txt").write_text("hi")
with tempfile.NamedTemporaryFile("w", suffix=".txt") as f:
    f.write("draft")
```

```python
# POOP
With(lambda: Tempfile.TemporaryDirectory()).do(
    lambda name: Path(name).joinpath("a.txt").write_text("hi")
)
With(lambda: Tempfile.NamedTemporaryFile("w", suffix=".txt")).do(
    lambda f: f.write("draft")
)
```

> `Tempfile` is in scope in every program, with no import. Its functions are messages of the class, under their names and with their parameters; a temporary file is a `File`, and `TemporaryDirectory` is an attribute of the class. `mkstemp` answers the new file's descriptor, an `int`, and its path, as Python's does; `tempdir` has no POOP form. `import tempfile` is refused with `import is forbidden — tempfile is already in scope as Tempfile, as in Tempfile.TemporaryFile()`.

## The `shutil` module

```python
# Python
import shutil

shutil.copy("a.txt", "b.txt")
shutil.copytree("site", "backup", ignore=shutil.ignore_patterns("*.map"))
shutil.rmtree("backup")
```

```python
# POOP
Shutil.copy("a.txt", "b.txt")
Shutil.copytree("site", "backup", ignore=Shutil.ignore_patterns("*.map"))
Shutil.rmtree("backup")
```

> `Shutil` is in scope in every program, with no import. Its functions are messages of the class, under their names and with their parameters, and `Error`, `SameFileError` and `SpecialFileError` are its attributes. A block a function calls, `ignore` or `copy_function`, is a `lambda`. The four functions that register archive formats have no POOP form. `import shutil` is refused with `import is forbidden — shutil is already in scope as Shutil, as in Shutil.copy("a.txt", "b.txt")`.

## The `zipfile` module

```python
# Python
import zipfile

with zipfile.ZipFile("notes.zip", "w", zipfile.ZIP_DEFLATED) as z:
    z.write("notes.txt")
print(zipfile.ZipFile("notes.zip").namelist())
```

```python
# POOP
With(lambda: Zipfile.ZipFile("notes.zip", "w", Zipfile.ZIP_DEFLATED)).do(
    lambda z: z.write("notes.txt")
)
Zipfile.ZipFile("notes.zip").namelist().print()
```

> `Zipfile` is in scope in every program, with no import. `ZipFile`, `ZipInfo` and `Path` are its attributes and answer Python's methods, `is_zipfile` is a message of the class, and its constants and exceptions are attributes. `PyZipFile` has no POOP form. `import zipfile` is refused with `import is forbidden — zipfile is already in scope as Zipfile, as in Zipfile.ZipFile("a.zip")`.

## The `tarfile` module

```python
# Python
import tarfile

with tarfile.open("site.tar.gz", "w:gz") as t:
    t.add("site")
with tarfile.open("site.tar.gz") as t:
    t.extractall("unpacked", filter="data")
```

```python
# POOP
With(lambda: Tarfile.open("site.tar.gz", "w:gz")).do(lambda t: t.add("site"))
With(lambda: Tarfile.open("site.tar.gz")).do(
    lambda t: t.extractall("unpacked", filter="data")
)
```

> `Tarfile` is in scope in every program, with no import. `open` and `is_tarfile` are messages of the class; `TarFile` and `TarInfo` are its attributes and answer Python's methods, and a `TarInfo`'s fields are assigned as Python's are. Its constants, exceptions and the three extraction filters are attributes. `import tarfile` is refused with `import is forbidden — tarfile is already in scope as Tarfile, as in Tarfile.open("a.tar.gz")`.

## The `configparser` module

```python
# Python
import configparser

config = configparser.ConfigParser()
config.read("app.ini")
port = config.getint("db", "port")
print(config["db"]["url"])
```

```python
# POOP
config = Configparser.ConfigParser()
config.read("app.ini")
port = config.getint("db", "port")
config.at("db").at("url").print()
```

> `Configparser` is in scope in every program, with no import. `ConfigParser`, `RawConfigParser`, `SectionProxy` and the three interpolations are its attributes and answer Python's methods; a parser and a section are read with `at` and written with `at_put`, as a `Dict` is. `optionxform` and `BOOLEAN_STATES` are assigned as Python's are, `optionxform` to a block, or written in a subclass's body. Its constants and exceptions are attributes. `converters` and `ConverterMapping` have no POOP form. `import configparser` is refused with `import is forbidden — configparser is already in scope as Configparser, as in Configparser.ConfigParser()`.

## The `contextlib` module

```python
# Python
from contextlib import suppress, ExitStack

with suppress(KeyError):
    del settings["debug"]
with ExitStack() as stack:
    for name in names:
        print(stack.enter_context(open(name)).read())
```

```python
# POOP
With(lambda: Contextlib.suppress(KeyError)).do(lambda _: settings.pop("debug"))
With(lambda: Contextlib.ExitStack()).do(
    lambda stack: names.do(
        lambda name: stack.enter_context(Path(name).open()).read().print()
    )
)
```

> `Contextlib` is in scope in every program, with no import. `suppress`, `closing`, `nullcontext`, `chdir`, `redirect_stdout`, `redirect_stderr` and `ExitStack` are its attributes, built by calling them and entered with `With`; `AsyncExitStack` is entered with `AsyncWith`. `contextmanager` decorates a method or block that yields, and `asynccontextmanager` an async method that yields; `aclosing` is entered with `AsyncWith`. `ContextDecorator` and the two abstract bases have no POOP form. `import contextlib` is refused with `import is forbidden — contextlib is already in scope as Contextlib, as in Contextlib.suppress(KeyError)`.

## The `io` module

```python
# Python
import io

buffer = io.StringIO()
buffer.write("hello")
print(buffer.getvalue())
```

```python
# POOP
buffer = Io.StringIO()
buffer.write("hello")
buffer.getvalue().print()
```

> `Io` is in scope in every program, with no import. `StringIO` and `BytesIO` are its attributes and answer a `File` kept in memory, with `getvalue` besides; `TextIOWrapper` reads a binary `File` as text. Its constants, `UnsupportedOperation` and `BlockingIOError` are attributes. `open`, `open_code`, `FileIO`, the buffered classes and the abstract bases have no POOP form: a file on disk is opened by `Path`. `import io` is refused with `import is forbidden — io is already in scope as Io, as in Io.StringIO()`.

## The `filecmp` module

```python
# Python
import filecmp

if not filecmp.cmp("a.txt", "b.txt", shallow=False):
    print("changed")
print(filecmp.dircmp("old", "new").left_only)
```

```python
# POOP
Filecmp.cmp("a.txt", "b.txt", shallow=False).if_false(lambda: "changed".print())
Filecmp.dircmp("old", "new").left_only.print()
```

> `Filecmp` is in scope in every program, with no import. `cmp`, `cmpfiles` and `clear_cache` are messages of the class; `dircmp` is its attribute, and a comparison's fields are attributes, as in Python. `DEFAULT_IGNORES` is a `list`. `import filecmp` is refused with `import is forbidden — filecmp is already in scope as Filecmp, as in Filecmp.cmp("a.txt", "b.txt")`.

## The `quopri` module

```python
# Python
import quopri

body = quopri.encodestring(text.encode("utf-8"))
print(quopri.decodestring(body).decode("utf-8"))
```

```python
# POOP
body = Quopri.encodestring(text.encode("utf-8"))
Quopri.decodestring(body).decode("utf-8").print()
```

> `Quopri` is in scope in every program, with no import. `encodestring`, `decodestring`, `encode` and `decode` are messages of the class, with `quopri`'s parameters; `encode` and `decode` take `File`s opened as bytes. `import quopri` is refused with `import is forbidden — quopri is already in scope as Quopri, as in Quopri.encodestring(b"a=b")`.

## The `reprlib` module

```python
# Python
import reprlib

log.info("got %s", reprlib.repr(rows))
short = reprlib.Repr(maxlist=3)
print(short.repr(rows))
```

```python
# POOP
log.info("got %s", Reprlib.repr(rows))
short = Reprlib.Repr(maxlist=3)
short.repr(rows).print()
```

> `Reprlib` is in scope in every program, with no import. `repr` is a message of the class; `Repr` is its attribute, and a `Repr`'s limits are attributes assigned as Python's are. `recursive_repr(fillvalue)` answers a block a class sends its own repr method to, as in `shown = Reprlib.recursive_repr()(lambda self: ...)`. `import reprlib` is refused with `import is forbidden — reprlib is already in scope as Reprlib, as in Reprlib.repr(xs)`.

## The `plistlib` module

```python
# Python
import plistlib

with open("Info.plist", "rb") as f:
    info = plistlib.load(f)
print(info["CFBundleName"])
```

```python
# POOP
info = With(lambda: Path("Info.plist").open("rb")).do(lambda f: Plistlib.load(f))
info.at("CFBundleName").print()
```

> `Plistlib` is in scope in every program, with no import. `load`, `loads`, `dump` and `dumps` are messages of the class, and a property list crosses as POOP's own values; `UID`, `FMT_XML`, `FMT_BINARY` and `InvalidFileException` are its attributes. `dict_type` has no POOP form. `import plistlib` is refused with `import is forbidden — plistlib is already in scope as Plistlib, as in Plistlib.loads(data)`.

## The `dbm` module

```python
# Python
import dbm

with dbm.open("cache", "c") as db:
    db["page"] = html
    print(db.get("hits", b"0"))
```

```python
# POOP
With(lambda: Dbm.open("cache", "c")).do(
    lambda db: [
        db.at_put("page", html),
        db.get("hits", b"0").print(),
    ]
)
```

> `Dbm` is in scope in every program, with no import. `open` and `whichdb` are messages of the class and `error` is its attribute; a database is read with `at` and written with `at_put`, as a `Dict` is, and `del db[key]` is `db.pop(key)`. The backends' own modules, `dbm.sqlite3`, `dbm.gnu`, `dbm.ndbm` and `dbm.dumb`, have no POOP form. `import dbm` is refused with `import is forbidden — dbm is already in scope as Dbm, as in Dbm.open("cache", "c")`.

## The `locale` module

```python
# Python
import locale

locale.setlocale(locale.LC_ALL, "")
print(locale.currency(1234.5, grouping=True))
names.sort(key=locale.strxfrm)
```

```python
# POOP
Locale.setlocale(Locale.LC_ALL, "")
Locale.currency(1234.5, grouping=True).print()
names.sort(key=Locale.strxfrm)
```

> `Locale` is in scope in every program, with no import. Every function of `locale` is a message of the class, the categories and `CHAR_MAX` are attributes, and `Error` is the class of its failures. `import locale` is refused with `import is forbidden — locale is already in scope as Locale, as in Locale.setlocale(Locale.LC_ALL, "")`.

## The `gettext` module

```python
# Python
import gettext

t = gettext.translation("app", "locale", fallback=True)
_ = t.gettext
print(_("Hello"))
print(t.ngettext("%d file", "%d files", n) % n)
```

```python
# POOP
t = Gettext.translation("app", "locale", fallback=True)
_ = t.gettext
_("Hello").print()
t.ngettext("{} file", "{} files", n).format(n).print()
```

> `Gettext` is in scope in every program, with no import. Its functions are messages of the class, and `NullTranslations` and `GNUTranslations` are its attributes and answer Python's methods. `install`, which binds `_` into Python's builtins, has no POOP form: bind `_` yourself, as above. `import gettext` is refused with `import is forbidden — gettext is already in scope as Gettext, as in Gettext.translation("app", "locale")`.

## The `codecs` module

```python
# Python
import codecs

decoder = codecs.getincrementaldecoder("utf-8")()
for chunk in chunks:
    print(decoder.decode(chunk), end="")
if data.startswith(codecs.BOM_UTF8):
    data = data[3:]
```

```python
# POOP
decoder = Codecs.getincrementaldecoder("utf-8")()
chunks.do(lambda chunk: decoder.decode(chunk).print(end=""))
data = data.removeprefix(Codecs.BOM_UTF8)
```

> `Codecs` is in scope in every program, with no import, and takes every codec and error handler Python has, `rot13` and `base64` as well as the text encodings. `encode`, `decode`, `lookup`, `register`, `unregister`, `register_error`, `lookup_error`, the `*_errors` handlers, the incremental codecs and `iterencode` and `iterdecode` are messages of the class, and `CodecInfo` and the byte-order marks are attributes. `open`, `EncodedFile` and the stream classes have no POOP form. `import codecs` is refused with `import is forbidden — codecs is already in scope as Codecs, as in Codecs.encode("olá", "utf-8")`.

## The `pickle` module

```python
# Python
import pickle

with open("scores.pkl", "wb") as f:
    pickle.dump(scores, f)
with open("scores.pkl", "rb") as f:
    scores = pickle.load(f)
```

```python
# POOP
Path("scores.pkl").write_bytes(Pickle.dumps(scores))
scores = Pickle.loads(Path("scores.pkl").read_bytes())
```

> `Pickle` is in scope in every program, with no import. `dumps` and `dump` write POOP's values, the program's own classes and their instances, as Python writes their twins; `loads` and `load` find every global the data names as Python's do, so data that calls `os.system` runs it, in a Python process of its own, and refuse with `Pickle.UnpicklingError` a value they rebuild that no POOP type twins. A program class is written by its name and found again in the program that loads the data, so a class made inside a method, or one built over `list` or an exception, is refused. `PickleBuffer` and the hooks a `Pickler` subclass overrides have no POOP form. `import pickle` is refused with `import is forbidden — pickle is already in scope as Pickle, as in Pickle.dumps(xs)`.

## The `shelve` module

```python
# Python
import shelve

with shelve.open("cache") as db:
    db["user"] = {"name": "ana"}
    print(db["user"]["name"], "user" in db)
```

```python
# POOP
db = Shelve.open("cache")
db.at_put("user", {"name": "ana"})
db.at("user").at("name").print()
db.includes("user").print()
db.close()
```

> `Shelve` is in scope in every program, with no import. `open` answers a `Shelf`, read and written with `Dict`'s spelling (`at`, `at_put`, `includes`, `get`, `pop`, `keys`, `len`) and closed by `close` or by `With`. Its keys are `str`, and its values are written and read through `Pickle`, so a shelf keeps POOP's values and the program's own classes and their instances, and refuses to load a value no POOP type twins with `Pickle.UnpicklingError`. `Shelf`'s constructor over a mapping, `BsdDbShelf` and `DbfilenameShelf` have no POOP form, nor do `serializer` and `deserializer`. `import shelve` is refused with `import is forbidden — shelve is already in scope as Shelve, as in Shelve.open("cache")`.

## The `poplib` module

```python
# Python
import poplib

pop = poplib.POP3("mail.example.com")
pop.user("ana")
pop.pass_("secret")
print(pop.stat()[0])
pop.quit()
```

```python
# POOP
pop = Poplib.POP3("mail.example.com")
pop.user("ana")
pop.pass_("secret")
pop.stat().at(0).print()
pop.quit()
```

> `Poplib` is in scope in every program, with no import. `POP3` and `POP3_SSL` connect as Python's do, and every command is a message under its name; replies are `bytes`. `POP3_SSL` and `stls` take an `Ssl` context; given none, they use `poplib`'s own default, which checks no certificate, as Python's do. `import poplib` is refused with `import is forbidden — poplib is already in scope as Poplib, as in Poplib.POP3("mail.example.com")`.

## The `smtplib` module

```python
# Python
import smtplib

with smtplib.SMTP("mail.example.com") as smtp:
    smtp.login("ana", "secret")
    refused = smtp.sendmail(
        "ana@example.com", ["bo@example.com"], "Subject: hi\n\nhello"
    )
print(refused)
```

```python
# POOP
With(lambda: Smtplib.SMTP("mail.example.com")).do(
    lambda smtp: [
        smtp.login("ana", "secret"),
        smtp.sendmail("ana@example.com", ["bo@example.com"], "Subject: hi\n\nhello"),
    ]
).at(1).print()
```

> `Smtplib` is in scope in every program, with no import. `SMTP` and `SMTP_SSL` connect as Python's do, and every command is a message under its name; a reply is a `(code, bytes)` tuple. `send_message` takes a `Message` built by `Email`, and `auth` a block over the server's challenge. `SMTP_SSL` and `starttls` take an `Ssl` context; given none, they use `smtplib`'s own default, which checks no certificate, as Python's do. `import smtplib` is refused with `import is forbidden — smtplib is already in scope as Smtplib, as in Smtplib.SMTP("mail.example.com")`.

## The `imaplib` module

```python
# Python
import imaplib

with imaplib.IMAP4("mail.example.com") as imap:
    imap.login("ana", "secret")
    imap.select("INBOX")
    typ, data = imap.search(None, "ALL")
    print(len(data[0].split()))
```

```python
# POOP
class Inbox(object):
    def count(self, imap):
        imap.login("ana", "secret")
        imap.select("INBOX")
        typ, data = imap.search(None, "ALL")
        data.at(0).split().len().print()


With(lambda: Imaplib.IMAP4("mail.example.com")).do(lambda imap: Inbox().count(imap))
```

> `Imaplib` is in scope in every program, with no import. `IMAP4` and `IMAP4_SSL` connect as Python's do, every command is a message under its name, and each answers a `(typ, data)` tuple of a `str` and a `list` of `bytes`. `authenticate` takes a block over the server's challenge. `IMAP4_stream` speaks to a command the shell runs, as in Python; `idle` has no POOP form. `import imaplib` is refused with `import is forbidden — imaplib is already in scope as Imaplib, as in Imaplib.IMAP4("mail.example.com")`.

## The `ftplib` module

```python
# Python
import ftplib

with ftplib.FTP("ftp.example.com", "ana", "secret") as ftp:
    ftp.retrlines("RETR a.txt", lambda line: print(line.upper()))
    with open("up.bin", "rb") as f:
        ftp.storbinary("STOR up.bin", f)
```

```python
# POOP
With(lambda: Ftplib.FTP("ftp.example.com", "ana", "secret")).do(
    lambda ftp: [
        ftp.retrlines("RETR a.txt", lambda line: line.upper().print()),
        With(lambda: Path("up.bin").open("rb")).do(
            lambda f: ftp.storbinary("STOR up.bin", f)
        ),
    ]
)
```

> `Ftplib` is in scope in every program, with no import. `FTP` and `FTP_TLS` connect as Python's do, and every command is a message under its name. A callback is a block, and a file to store is a `File` opened as binary. `mlsd` answers a `list` where Python answers a generator. `ntransfercmd`, `transfercmd`, `makeport`, `makepasv`, `sendport` and `sendeprt` have no POOP form. `import ftplib` is refused with `import is forbidden — ftplib is already in scope as Ftplib, as in Ftplib.FTP("ftp.example.com")`.

## The `socketserver` module

```python
# Python
import socketserver


class Echo(socketserver.StreamRequestHandler):
    def handle(self):
        self.wfile.write(self.rfile.readline().upper())


with socketserver.TCPServer(("127.0.0.1", 9000), Echo) as server:
    server.serve_forever()
```

```python
# POOP
class Echo(Socketserver.StreamRequestHandler):
    def handle(self):
        self.wfile.write(self.rfile.readline().upper())


With(lambda: Socketserver.TCPServer(("127.0.0.1", 9000), Echo)).do(
    lambda server: server.serve_forever()
)
```

> `Socketserver` is in scope in every program, with no import. A program subclasses `BaseRequestHandler`, `StreamRequestHandler` or `DatagramRequestHandler` and hands the class to a server, as in Python; a server's settings are class attributes of a subclass. `request` is a `socket` that answers `recv`, `send`, `sendall`, `sendto`, `getpeername` and `getsockname`. The forking servers and `ForkingMixIn` handle each request in a child process, as in Python; `ThreadingMixIn` has no POOP form. `import socketserver` is refused with `import is forbidden — socketserver is already in scope as Socketserver, as in class Echo(Socketserver.StreamRequestHandler)`.

## The `xmlrpc` package

```python
# Python
import xmlrpc.client
from xmlrpc.server import SimpleXMLRPCServer

proxy = xmlrpc.client.ServerProxy("http://127.0.0.1:8000")
print(proxy.add(2, 3))

server = SimpleXMLRPCServer(("127.0.0.1", 8000))
server.register_function(lambda a, b: a + b, "add")
server.serve_forever()
```

```python
# POOP
proxy = Xmlrpc.client.ServerProxy("http://127.0.0.1:8000")
proxy.add(2, 3).print()

server = Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 8000))
server.register_function(lambda a, b: a + b, "add")
server.serve_forever()
```

> `Xmlrpc` is in scope in every program, with no import, and holds `client` and `server` as attributes, as `Http` holds its modules. A `ServerProxy` answers every message it does not understand with the remote method of that name, except a name that starts with `_`, which Python's server would refuse too (ADR 210). `register_function` needs a name for a lambda; `register_instance` exposes only the public methods a program's class defines. A `MultiCall` answers a `list`. `transport` must be none, and `context` is an `Ssl` context or none. `import xmlrpc` is refused with `import is forbidden — xmlrpc is already in scope as Xmlrpc, as in Xmlrpc.client.ServerProxy("http://localhost:8000")`.

## The `stat` module

```python
# Python
import stat
from pathlib import Path

mode = Path("notes").stat().st_mode
print(stat.S_ISDIR(mode))
print(stat.filemode(mode))
```

```python
# POOP
mode = Path("notes").stat().st_mode
Stat.S_ISDIR(mode).print()
Stat.filemode(mode).print()
```

> `Stat` is in scope in every program, with no import. Its constants are `Int` attributes of the class, and `S_IMODE`, `S_IFMT`, the `S_IS*` tests and `filemode` are messages of the class. `import stat` is refused with `import is forbidden — stat is already in scope as Stat, as in Stat.filemode(Path("a.txt").stat().st_mode)`.

## The `getpass` module

```python
# Python
import getpass

user = getpass.getuser()
secret = getpass.getpass(f"Password for {user}: ")
```

```python
# POOP
user = Getpass.getuser()
secret = Getpass.getpass("Password for " + user + ": ")
```

> `Getpass` is in scope in every program, with no import. `getpass` answers the line typed without echoing it, and `getuser` the login name. Without a terminal, `getpass` prints `Warning: Password input may be echoed.` and emits no `GetPassWarning`. `import getpass` is refused with `import is forbidden — getpass is already in scope as Getpass, as in Getpass.getuser()`.

## The `contextvars` module

```python
# Python
import contextvars

user = contextvars.ContextVar("user", default="nobody")
with user.set("ana"):
    print(user.get())
ctx = contextvars.copy_context()
ctx.run(user.set, "bia")
print(ctx[user], user.get())
```

```python
# POOP
user = Contextvars.ContextVar("user", default="nobody")
With(lambda: user.set("ana")).do(lambda _: user.get().print())
ctx = Contextvars.copy_context()
ctx.run(lambda: user.set("bia"))
ctx.at(user).print()
user.get().print()
```

> `Contextvars` is in scope in every program, with no import. `ContextVar`, `Token` and `Context` are reached through it, and `copy_context` is its message. `With` enters the `Token` that `set` answers, and resets the variable when the body ends. A `Context` is read with `Dict`'s spelling, `run` takes a block, and the context lists only the variables the program built. Each task `Async` starts runs in a copy of the context. `import contextvars` is refused with `import is forbidden — contextvars is already in scope as Contextvars, as in Contextvars.ContextVar("user")`.

## The `netrc` module

```python
# Python
import netrc

login, account, password = netrc.netrc().authenticators("ftp.example.com")
```

```python
# POOP
login, account, password = Netrc.netrc().authenticators("ftp.example.com")
```

> `Netrc` is in scope in every program, with no import. `netrc` is its attribute, and a file's `hosts` and `macros` are attributes, as in Python; `NetrcParseError` is `Netrc.NetrcParseError`. `import netrc` is refused with `import is forbidden — netrc is already in scope as Netrc, as in Netrc.netrc().authenticators("example.com")`.

## The `compression.zstd` module

```python
# Python
from compression import zstd

packed = zstd.compress(b"poop " * 100, level=19)
with zstd.open("notes.txt.zst", "rt") as f:
    print(f.read())
```

```python
# POOP
packed = Zstd.compress(b"poop " * 100, level=19)
With(lambda: Zstd.open("notes.txt.zst", "rt")).do(lambda f: f.read().print())
```

> `Zstd` is in scope in every program, with no import. Its constants are attributes, `compress`, `decompress`, `open`, `train_dict`, `finalize_dict`, `get_frame_info` and `get_frame_size` are messages of the class, under their names and with their parameters, and `ZstdCompressor`, `ZstdDecompressor`, `ZstdDict`, the enums `CompressionParameter`, `DecompressionParameter` and `Strategy`, and `ZstdError` are its attributes. `import compression.zstd` and `from compression import zstd` are refused with `import is forbidden — compression.zstd is already in scope as Zstd, as in Zstd.compress(b"data")`.

## The `errno` module

```python
# Python
import errno

try:
    open("nope.txt")
except OSError as e:
    print(errno.errorcode[errno.ENOENT])
```

```python
# POOP
Try(lambda: Path("nope.txt").read_text()).except_(
    FileNotFoundError, lambda e: Errno.errorcode.at(Errno.ENOENT).print()
).run()
```

> `Errno` is in scope in every program, with no import. Every code is an `int` attribute of the class, as in Python, and `errorcode` a `dict` from each code to its name; the codes are those of the system the program runs on. A caught `OSError` answers no `errno`, so a program catches the subclass, `FileNotFoundError` here, rather than comparing codes. `import errno` is refused with `import is forbidden — errno is already in scope as Errno, as in Errno.ENOENT`.

## The `keyword` module

```python
# Python
import keyword

if keyword.iskeyword(name):
    name = name + "_"
```

```python
# POOP
name = Keyword.iskeyword(name).if_true_if_false(lambda: name + "_", lambda: name)
```

> `Keyword` is in scope in every program, with no import. `iskeyword` and `issoftkeyword` are messages of the class and take a `str`; `kwlist` and `softkwlist` are its attributes, each a `list` of `str`s. `import keyword` is refused with `import is forbidden — keyword is already in scope as Keyword, as in Keyword.iskeyword("class")`.

## The `ipaddress` module

```python
# Python
import ipaddress

net = ipaddress.ip_network("10.0.0.0/30")
for host in net.hosts():
    print(host)
print(ipaddress.ip_address("10.0.0.1") in net)
```

```python
# POOP
net = Ipaddress.ip_network("10.0.0.0/30")
net.hosts().do(lambda host: host.print())
net.includes(Ipaddress.ip_address("10.0.0.1")).print()
```

> `Ipaddress` is in scope in every program, with no import. Its factories and six classes answer what Python's do, and every attribute is an attribute. A network is a collection of its addresses: `address in net` is `net.includes(address)` and `net[i]` is `net.at(i)`. `IPv4Interface` has no `ipv6_mapped`, which raises in Python. `import ipaddress` is refused with `import is forbidden — ipaddress is already in scope as Ipaddress, as in Ipaddress.ip_address("192.0.2.1")`.

## The `sched` module

```python
# Python
import sched
import time

s = sched.scheduler(time.monotonic, time.sleep)
event = s.enter(1, 1, print, ("hello ada",))
s.enter(2, 1, lambda: print("bye"))
s.cancel(event)
s.run()
```

```python
# POOP
s = Sched.scheduler()
event = s.enter(1, 1, lambda name: ("hello " + name).print(), ("ada",))
s.enter(2, 1, lambda: "bye".print())
s.cancel(event)
s.run()
```

> `Sched` is in scope in every program, with no import, and holds `scheduler` and `Event`. An action is a block; the clock and the wait are blocks too, `Time.monotonic` and `Time.sleep` unless the program passes its own. Times, delays and priorities are numbers. An event is a `tuple` whose fields are attributes. `import sched` is refused with `import is forbidden — sched is already in scope as Sched, as in Sched.scheduler()`.

## The `mailbox` module

```python
# Python
import mailbox

box = mailbox.mbox("inbox")
key = box.add("Subject: hi\n\nhello\n")
print(box[key]["Subject"], len(box))
for message in box:
    print(message.get_flags())
box.close()
```

```python
# POOP
box = Mailbox.mbox("inbox")
key = box.add("Subject: hi\n\nhello\n")
box.at(key).at("Subject").print()
box.len().print()
box.do(lambda message: message.get_flags().print())
box.close()
```

> `Mailbox` is in scope in every program, with no import. `mbox`, `Maildir`, `MH` and `MMDF` are built from a path and read and written with `Dict`'s spelling (`at`, `at_put`, `includes`, `get`, `pop`, `keys`, `len`); a mailbox is a collection of its messages. A message read from one is an `Email` message under its format's name, `mboxMessage`, `MaildirMessage`, `MHMessage` or `MMDFMessage`. `Babyl` and `BabylMessage`, which Python 3.15 cannot read back, and `get_file` have no POOP form. `import mailbox` is refused with `import is forbidden — mailbox is already in scope as Mailbox, as in Mailbox.mbox("inbox")`.

## The `wave` module

```python
# Python
import wave

with wave.open("tone.wav", "rb") as r:
    print(len(r.readframes(r.getnframes())))
```

```python
# POOP
With(lambda: Wave.open("tone.wav", "rb")).do(
    lambda r: r.readframes(r.getnframes()).len().print()
)
```

> `Wave` is in scope in every program, with no import. `open` is a message of the class, and `Wave_read`, `Wave_write`, `Error` and the format constants are its attributes. `import wave` is refused with `import is forbidden — wave is already in scope as Wave, as in Wave.open("tone.wav")`.

## The `platform` module

```python
# Python
import platform

info = platform.uname()
print(f"{info.system} {info.release} on {info.machine}")
print("Python " + platform.python_version())
```

```python
# POOP
info = Platform.uname()
"{} {} on {}".format(info.system, info.release, info.machine).print()
("Python " + Platform.python_version()).print()
```

> `Platform` is in scope in every program, with no import. Its queries are messages of the class, under `platform`'s names; `uname` answers a named tuple of six fields, the processor last. `import platform` is refused with `import is forbidden — platform is already in scope as Platform, as in Platform.system()`.

## The `traceback` module

```python
# Python
import traceback

try:
    1 / 0
except ZeroDivisionError:
    traceback.print_exc()
```

```python
# POOP
Try(lambda: 1 / 0).except_(ZeroDivisionError, lambda e: Traceback.print_exc()).run()
```

> `Traceback` is in scope in every program, with no import. `format_exception`, `format_exc` and `print_exc` format the error a handler caught as the uncaught report prints it, from the program's own frames. `import traceback` is refused with `import is forbidden — traceback is already in scope as Traceback, as in Traceback.format_exc()`.

## The `ssl` module

```python
# Python
import ssl, urllib.request

context = ssl.create_default_context(cafile="ca.pem")
context.minimum_version = ssl.TLSVersion.TLSv1_3
print(urllib.request.urlopen("https://intranet.example", context=context).status)
```

```python
# POOP
context = Ssl.create_default_context(cafile="ca.pem")
context.minimum_version = Ssl.TLSVersion.TLSv1_3
Urllib.request.urlopen("https://intranet.example", context=context).status.print()
```

> `Ssl` is in scope in every program, with no import. It builds the context a client or a server takes: `create_default_context` and `SSLContext`, its enums and constants, and `ssl`'s exceptions. A context is configured as Python's is: `check_hostname = False` and then `verify_mode = Ssl.CERT_NONE` turn verification off, and an old `TLSVersion` or any cipher string is taken. Sockets are never wrapped by hand. `import ssl` is refused with `import is forbidden — ssl is already in scope as Ssl, as in Ssl.create_default_context()`.

## The `warnings` module

```python
# Python
import warnings

warnings.warn("old API", DeprecationWarning, stacklevel=2)
warnings.simplefilter("error", RuntimeWarning)
with warnings.catch_warnings(record=True, action="always") as log:
    warnings.warn("kept")
    print(log[0].message)
```

```python
# POOP
Warnings.warn("old API", DeprecationWarning, 2)
Warnings.simplefilter("error", RuntimeWarning)
With(lambda: Warnings.catch_warnings(record=True, action="always")).do(
    lambda log: [Warnings.warn("kept"), log.at(0).message.message().print()]
)
```

> `Warnings` is in scope in every program, with no import, and `Warning` and its eleven builtin subclasses are names a program writes, under `Exception` as in Python. A warning names the program's line, and the program is `__main__` to a filter's `module`. `import warnings` is refused with `import is forbidden — warnings is already in scope as Warnings, as in Warnings.warn("careful")`.

## The `timeit` module

```python
# Python
import timeit

cost = timeit.timeit(lambda: "-".join(["a", "b"]), number=10000)
best = min(timeit.repeat('"-".join(["a", "b"])', repeat=3, number=10000))
start = timeit.default_timer()
```

```python
# POOP
cost = Timeit.timeit(lambda: "-".join(["a", "b"]), number=10000)
best = Timeit.repeat(lambda: "-".join(["a", "b"]), repeat=3, number=10000).min()
start = Timeit.default_timer()
```

> `Timeit` is in scope in every program, with no import, and holds `Timer`, `timeit`, `repeat` and `default_timer`. What is timed is a block: code in a string would be `exec`, so `Timeit.timeit("1 + 1")` is refused with `#timeit expects a block as its stmt, got a str — write .timeit(lambda: …)`. `import timeit` is refused with `import is forbidden — timeit is already in scope as Timeit, as in Timeit.timeit(lambda: 2 ** 10, number=1000)`.

## The `subprocess` module

```python
# Python
import subprocess

done = subprocess.run(["git", "status", "--short"], capture_output=True, text=True)
print(len(done.stdout.splitlines()))
print(subprocess.check_output(["echo", "hi"]))
print(subprocess.getoutput("ls | wc -l"))
with subprocess.Popen(["cat"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:
    print(p.communicate(b"hi"))
```

```python
# POOP
done = Subprocess.run(["git", "status", "--short"], capture_output=True, text=True)
done.stdout.splitlines().len().print()
Subprocess.check_output(["echo", "hi"]).print()
Subprocess.getoutput("ls | wc -l").print()
With(
    lambda: Subprocess.Popen(["cat"], stdin=Subprocess.PIPE, stdout=Subprocess.PIPE)
).do(lambda p: p.communicate(b"hi").repr().print())
```

> `Subprocess` is in scope in every program, with no import, and answers every name of `subprocess`. The program is a list of words or a `str`, and `shell=True` hands a line to the shell, as in Python. A `Popen`'s pipes are `File`s. `import subprocess` is refused with `import is forbidden — subprocess is already in scope as Subprocess, as in Subprocess.run(["ls", "-l"])`.

## The `os` module

```python
# Python
import os

here = os.getcwd()
os.mkdir("build")
names = os.listdir(".")
home = os.environ.get("HOME", "/")
print(os.path.join(home, "notes.txt"))
print(os.path.exists("build"))
os.rename("build", "dist")
status = os.system("make")
pid = os.fork()
if pid == 0:
    os.execvp("echo", ["echo", "child"])
print(os.waitpid(pid, 0))
```

```python
# POOP
here = Os.getcwd()
Os.mkdir("build")
names = Os.listdir(".")
home = Os.environ.get("HOME", "/")
Os.path.join(home, "notes.txt").print()
Os.path.exists("build").print()
Os.rename("build", "dist")
status = Os.system("make")
pid = Os.fork()
(pid == 0).if_true(lambda: Os.execvp("echo", ["echo", "child"]))
Os.waitpid(pid, 0).repr().print()
```

> `Os` is in scope in every program, with no import, and holds every public name of Python's `os`: `getcwd`, `listdir`, `environ`, `path`, `getenv`, `makedirs`, `stat`, `walk`, the calls that start, replace, signal and wait for a process, and the rest. `os.environ["HOME"]` is `Os.environ.at("HOME")`, and `os.environ["X"] = "1"` is `Os.environ.at_put("X", "1")`. `os._exit` has no POOP form: a leading underscore is never sent. `import os` is refused with `import is forbidden — os is already in scope as Os, as in Os.getcwd()`.

## The `unittest` module

```python
# Python
import unittest


class TestSum(unittest.TestCase):
    def test_sum(self):
        self.assertEqual(sum([1, 2, 3]), 6)

    def test_divide_by_zero(self):
        with self.assertRaises(ZeroDivisionError):
            1 / 0


unittest.main()
```

```python
# POOP
class TestSum(Unittest.TestCase):
    def test_sum(self):
        self.assertEqual([1, 2, 3].sum(), 6)

    def test_divide_by_zero(self):
        self.assertRaises(ZeroDivisionError, lambda: 1 / 0)


Unittest.main()
```

> `Unittest` is in scope in every program, with no import, and holds `TestCase`, `SkipTest` and `main`. `assertRaises` takes a block, since `with` is banned, and answers the error it caught. `skip`, `skipIf`, `skipUnless` and `expectedFailure` are sent the test, as in `test_later = Unittest.skip("why")(lambda self: ...)`; a test also skips itself with `self.skipTest("why")`. `import unittest` is refused with `import is forbidden — unittest is already in scope as Unittest, as in class TestSum(Unittest.TestCase)`.

## The `cmd` module

```python
# Python
import cmd


class Shell(cmd.Cmd):
    prompt = "> "

    def do_greet(self, arg):
        """Greet someone."""
        print(f"Hello, {arg}!")

    def do_quit(self, arg):
        return True


Shell().cmdloop()
```

```python
# POOP
class Shell(Cmd.Cmd):
    prompt = "> "

    def do_greet(self, arg):
        """Greet someone."""
        ("Hello, " + arg + "!").print()

    def do_quit(self, arg):
        return True


Shell().cmdloop()
```

> `Cmd` is in scope in every program, with no import, and holds `Cmd.Cmd`, which a program subclasses. `import cmd` is refused with `import is forbidden — cmd is already in scope as Cmd, as in class Shell(Cmd.Cmd)`.

## The `stringprep` module

```python
# Python
import stringprep

if stringprep.in_table_c11(c):
    c = ""
```

```python
# POOP
c = Stringprep.in_table_c11(c).if_true_if_false(lambda: "", lambda: c)
```

> `Stringprep` is in scope in every program, with no import. Its eighteen table lookups are messages of the class and take a `str` of one character. `import stringprep` is refused with `import is forbidden — stringprep is already in scope as Stringprep, as in Stringprep.in_table_c11(" ")`.

## The `pickletools` module

```python
# Python
import pickletools

for opcode, arg, pos in pickletools.genops(data):
    print(opcode.name, arg)
```

```python
# POOP
Pickletools.genops(data).do(lambda op: "{} {}".format(op.at(0), op.at(1)).print())
```

> `Pickletools` is in scope in every program, with no import. `genops` answers a `list` of tuples whose first item is the opcode's name, a `str`, where Python's generator yields an `OpcodeInfo`. `import pickletools` is refused with `import is forbidden — pickletools is already in scope as Pickletools, as in Pickletools.dis(Pickle.dumps(xs))`.

## The `linecache` module

```python
# Python
import linecache

line = linecache.getline("notes.txt", 2)
```

```python
# POOP
line = Linecache.getline("notes.txt", 2)
```

> `Linecache` is in scope in every program, with no import. `getline`, `clearcache` and `checkcache` are messages of the class; a file is a `str` or a `Path`. `import linecache` is refused with `import is forbidden — linecache is already in scope as Linecache, as in Linecache.getline("notes.txt", 1)`.

## The `fileinput` module

```python
# Python
import fileinput

with fileinput.input("notes.txt", inplace=True) as lines:
    for line in lines:
        print(f"{lines.lineno()}: {line}", end="")
```

```python
# POOP
With(lambda: Fileinput.input("notes.txt", inplace=True)).do(
    lambda lines: lines.do(lambda line: f"{lines.lineno()}: {line}".print(end=""))
)
```

> `Fileinput` is in scope in every program, with no import. `Fileinput.input()` and `Fileinput.FileInput()` walk the lines of their files, and `filename`, `lineno` and the rest are messages of both and of the class. `import fileinput` is refused with `import is forbidden — fileinput is already in scope as Fileinput, as in Fileinput.input("notes.txt")`.

## The `queue` module

```python
# Python
import queue

q = queue.Queue()
q.put(job)
try:
    job = q.get(timeout=1)
except queue.Empty:
    job = None
```

```python
# POOP
q = Queue.Queue()
q.put(job)
job = Try(lambda: q.get(True, 1)).except_(Queue.Empty, lambda e: None).run()
```

> `Queue` is in scope in every program, with no import, and holds `queue.__all__`: `Queue.Queue`, `Queue.LifoQueue`, `Queue.PriorityQueue`, `Queue.SimpleQueue`, `Queue.Empty`, `Queue.Full` and `Queue.ShutDown`. A queue waits as Python's does, for another `Threading` thread to put, take or mark a task done: `get` on an empty queue and `put` on a full one wait for `timeout` seconds, or until another thread acts, and `join` waits for every `task_done`. `import queue` is refused with `import is forbidden — queue is already in scope as Queue, as in Queue.Queue()`.

## The `atexit` module

```python
# Python
import atexit


@atexit.register
def goodbye():
    print("bye")
```

```python
# POOP
Atexit.register(lambda: "bye".print())
```

> `Atexit` is in scope in every program, with no import. `register` is sent the block, and answers it, as Python's does. The blocks run when the interpreter exits, last registered first. `import atexit` is refused with `import is forbidden — atexit is already in scope as Atexit, as in Atexit.register(lambda: "bye".print())`.

## The `webbrowser` module

```python
# Python
import webbrowser

webbrowser.get("firefox").open_new_tab("https://python.org")
```

```python
# POOP
Webbrowser.get("firefox").open_new_tab("https://python.org")
```

> `Webbrowser` is in scope in every program, with no import. `get` answers a `BaseBrowser`, and `register` takes one `get` answered as its `instance`, with no class. `import webbrowser` is refused with `import is forbidden — webbrowser is already in scope as Webbrowser, as in Webbrowser.open("https://python.org")`.

## The `mmap` module

```python
# Python
import mmap

with open("data.bin", "r+b") as f:
    m = mmap.mmap(f.fileno(), 0)
    m[0] = 72
    m.close()
```

```python
# POOP
f = Path("data.bin").open("r+b")
m = Mmap.mmap(f.fileno(), 0)
m.at_put(0, 72)
m.close()
f.close()
```

> `Mmap` is in scope in every program, with no import, and holds `Mmap.mmap`. A map is built from a file's descriptor, from the file itself, opened as bytes, or from `-1` ([ADR 355](doc/adr/0355-a-descriptor-goes-where-python-takes-one.md)). `m[i]`, `m[i] = b` and `m[a:b]` are `m.at(i)`, `m.at_put(i, b)` and `m.slice(a, b)`. `import mmap` is refused with `import is forbidden — mmap is already in scope as Mmap, as in Mmap.mmap(Path("data.bin").open("r+b"), 0)`.

## The `threading` module

```python
# Python
import threading

lock = threading.Lock()
done = []


def work(n):
    with lock:
        done.append(n)


threads = [threading.Thread(target=work, args=(n,)) for n in range(3)]
for t in threads:
    t.start()
for t in threads:
    t.join()
```

```python
# POOP
lock = Threading.Lock()
done = []
threads = list(
    range(3).map(
        lambda n: Threading.Thread(
            target=lambda n: With(lambda: lock).do(lambda _: done.append(n)),
            args=(n,),
        )
    )
)
threads.do(lambda t: t.start())
threads.do(lambda t: t.join())
```

> `Threading` is in scope in every program, with no import, and holds `threading.__all__` but the tracing and profiling hooks. A thread runs a block, or a subclass's `run`, and the block is handed the POOP values the program gave. A lock, a condition or a semaphore is entered with `With`. `threading.excepthook = hook` is `Threading.excepthook = lambda args: …`. `import threading` is refused with `import is forbidden — threading is already in scope as Threading, as in Threading.Thread(target=lambda: "hi".print()).start()`.

## The `signal` module

```python
# Python
import signal
import threading

stopping = threading.Event()
signal.signal(signal.SIGTERM, lambda signum, frame: stopping.set())
signal.raise_signal(signal.SIGTERM)
print(stopping.is_set())
```

```python
# POOP
stopping = Threading.Event()
Signal.signal(Signal.SIGTERM, lambda signum, frame: stopping.set())
Signal.raise_signal(Signal.SIGTERM)
stopping.is_set().print()
```

> `Signal` is in scope in every program, with no import, and holds every public name of `signal`. A handler is a block, called with the signal's number and `None` where Python passes the frame. An error it raises reaches the program as raised, with its class and its cause, whatever call it interrupted. `import signal` is refused with `import is forbidden — signal is already in scope as Signal, as in Signal.signal(Signal.SIGTERM, lambda signum, frame: "bye".print())`.

## The `multiprocessing` module

```python
# Python
import multiprocessing

ctx = multiprocessing.get_context("fork")
results = ctx.Queue()


def work(n):
    results.put(n * n)


workers = [ctx.Process(target=work, args=(n,)) for n in range(3)]
for p in workers:
    p.start()
print(sorted(results.get() for _ in range(3)))
for p in workers:
    p.join()
```

```python
# POOP
ctx = Multiprocessing.get_context("fork")
results = ctx.Queue()
workers = list(
    range(3).map(lambda n: ctx.Process(target=lambda n: results.put(n * n), args=(n,)))
)
workers.do(lambda p: p.start())
[list(range(3).map(lambda _: results.get())).sorted()].print()
workers.do(lambda p: p.join())
```

> `Multiprocessing` is in scope in every program, with no import. A process runs a block, or a subclass's `run`, in a "fork" child: Python sends a "spawn" or "forkserver" child its target pickled, and a block does not pickle, so starting one raises `Pickle.PicklingError`. A program that chooses no method runs in "fork" where the system has it, so `Multiprocessing.Process(target=lambda: "hi".print()).start()` runs as written ([ADR 234](doc/adr/0234-a-process-forks-unless-the-program-chooses-another-method.md)). Values cross through `Queue` and `Pipe` as `Pickle` writes them, a `Pool` forks its workers for each call, and a `Manager`'s forked server holds POOP values its proxies share, and `Value` and `Array` hold C values in shared memory. `import multiprocessing` is refused with `import is forbidden — multiprocessing is already in scope as Multiprocessing, as in Multiprocessing.get_context("fork").Process(target=lambda: "hi".print()).start()`.

## The `selectors` module

```python
# Python
import selectors
import socket

a, b = socket.socketpair()
sel = selectors.DefaultSelector()
sel.register(a, selectors.EVENT_READ, lambda sock: print(sock.recv(10)))
b.sendall(b"hello")
for key, events in sel.select(1.0):
    key.data(key.fileobj)
sel.close()
```

```python
# POOP
a, b = Socket.socketpair()
sel = Selectors.DefaultSelector()
sel.register(a, Selectors.EVENT_READ, lambda sock: sock.recv(10).print())
b.sendall(b"hello")
sel.select(1.0).do(lambda ready: ready.at(0).data(ready.at(0).fileobj))
sel.close()
```

> `Selectors` is in scope in every program, with no import. A key's `fileobj` and `data` are the program's own objects. `sel.get_map()[a]` is `sel.get_map().at(a)`. `import selectors` is refused with `import is forbidden — selectors is already in scope as Selectors, as in Selectors.DefaultSelector()`.

## The `pwd` module

```python
# Python
import pwd

home = pwd.getpwnam("root").pw_dir
```

```python
# POOP
home = Pwd.getpwnam("root").pw_dir
```

> `Pwd` is in scope in every program, with no import. It is there on Unix, as Python's is. `import pwd` is refused with `import is forbidden — pwd is already in scope as Pwd, as in Pwd.getpwnam("root")`.

## The `grp` module

```python
# Python
import grp

name = grp.getgrgid(0).gr_name
```

```python
# POOP
name = Grp.getgrgid(0).gr_name
```

> `Grp` is in scope in every program, with no import. It is there on Unix, as Python's is. `import grp` is refused with `import is forbidden — grp is already in scope as Grp, as in Grp.getgrnam("root")`.

## The `termios` module

```python
# Python
import os
import termios

master, terminal = os.openpty()
mode = termios.tcgetattr(terminal)
mode[3] &= ~termios.ECHO
termios.tcsetattr(terminal, termios.TCSANOW, mode)
echo = termios.tcgetattr(terminal)[3] & termios.ECHO
```

```python
# POOP
master, terminal = Os.openpty()
mode = Termios.tcgetattr(terminal)
mode.at_put(3, mode.at(3) & Termios.ECHO.bit_invert())
Termios.tcsetattr(terminal, Termios.TCSANOW, mode)
echo = Termios.tcgetattr(terminal).at(3) & Termios.ECHO
```

> `Termios` is in scope in every program, with no import. It is there on Unix, as Python's is. A terminal is a descriptor or what answers `fileno`, `Sys.stdin` among them. `import termios` is refused with `import is forbidden — termios is already in scope as Termios, as in Termios.tcgetattr(Sys.stdin)`.

## The `tty` module

```python
# Python
import os
import termios
import tty

master, terminal = os.openpty()
before = tty.setcbreak(terminal)
os.write(master, b"k")
key = os.read(terminal, 1)
termios.tcsetattr(terminal, termios.TCSADRAIN, before)
```

```python
# POOP
master, terminal = Os.openpty()
before = Tty.setcbreak(terminal)
Os.write(master, b"k")
key = Os.read(terminal, 1)
Termios.tcsetattr(terminal, Termios.TCSADRAIN, before)
```

> `Tty` is in scope in every program, with no import. It is there on Unix, as Python's is. `import tty` is refused with `import is forbidden — tty is already in scope as Tty, as in Tty.setcbreak(Sys.stdin)`.

## The `sys` module

```python
# Python
import sys

print(sys.argv)
for line in sys.stdin:
    print(line.upper(), end="")
print("done", file=sys.stderr)
sys.exit(len(sys.argv) - 1)
```

```python
# POOP
Sys.argv.repr().print()
Sys.stdin.do(lambda line: line.upper().print(end=""))
"done".print(file=Sys.stderr)
Sys.exit(Sys.argv.len() - 1)
```

> `Sys` is in scope in every program, with no import. `argv` and the three streams are read when they are sent, so a program sees the arguments it was run with and the stream `Contextlib.redirect_stdout` put in place; a stream is a `File` opened as text, and `Sys.stdout = Io.StringIO()` puts one in place, as Python's assignment does. Every `#print` takes `file`, as Python's `print` does ([ADR 254](doc/adr/0254-sys-mirrors-what-a-program-reads-of-its-run.md)).

## Coming from Smalltalk

POOP is read by Python's parser, so Smalltalk's own spellings are syntax errors. The hint on each one names what replaces it:

| Smalltalk | POOP |
|---|---|
| `x := 1` | `x = 1` |
| `^ x` in a method | `return x` |
| `lambda: ^ x`, a caret in a block | `lambda: x`, since a block answers its expression |
| `[ :x \| x + 1 ]` | `lambda x: x + 1` |
| `[ :a :b \| a + b ]` | `lambda a, b: a + b` |
| `$a` | `'a'`, a string of one character |
| `x.print().`, a period closing the statement | `x.print()`, since a statement ends with its line |
| `x print` | `x.print()` |
| `x at: 0 put: 3` | `x.at_put(0, 3)`, the parts of a keyword selector joined by `_` |
| `x > 3 ifTrue: [ 'big' print ]` | `(x > 3).if_true(lambda: "big".print())` |
| `xs size`, `xs collect: [ :e \| e * 2 ]` | `xs.len()`, `xs.map(lambda e: e * 2)`, Python's names, which the hint proposes |

A period after a number parses and gets no hint: `x = 1.` is the float `1.0`.

The hint on a message with no dot opens with "if", since a slip such as `x = y z` reads the same to the parser. Inside brackets the parser asks about a missing comma, and the hint follows its question: `xs.do(lambda x: x print)` answers `invalid syntax. Perhaps you forgot a comma? — or, if print is a message, write obj.print()`. A comma missing between two names, as in `f(a b)`, has the same report and gets the same hint.

A selector POOP spells differently is answered with POOP's spelling, by the hint on the syntax error and by the refusal when the program runs. `xs inject: 0 into: [ :a :b | a + b ]` is hinted as `obj.reduce(…)`, and `xs.injectInto(0, block)` is refused with `Smalltalk's #injectInto is #reduce here`. `reject:` is `filter_false`. Where no single message answers, the answer is the code to write: `xs addFirst: 0` is `.insert(0, item)`.

## What has no recipe

Some Python has no POOP translation at all, and looking for one is the wrong move — these are bans by design, not gaps waiting to be filled.

| Python | Why there is no POOP form |
|---|---|
| `open(...)` | A file is opened by a path: `Path("data.txt").open()`. `io`'s `open` and `FileIO` are not mirrored; `Io.StringIO` and `Io.BytesIO` keep a file in memory. |
| `import anything` | The standard library is already in scope, and the list is closed (ADR 286) — POOP mirrors one hundred and twenty-two stdlib modules, `math` as `Math`, `random` as `Random`, `statistics` as `Statistics`, `json` as `Json`, `re` as `Re`, `decimal` as `Decimal`, `textwrap` as `Textwrap`, `string` as `String`, `fractions` as `Fraction`, `heapq` as `Heapq`, `itertools` as `Itertools`, `bisect` as `Bisect`, `csv` as `Csv`, `glob` as `Glob`, `fnmatch` as `Fnmatch`, `enum` as `Enum`, `IntEnum`, `StrEnum`, `Flag`, `IntFlag` and `auto`, `datetime` as its five types `Date`, `Time`, `DateTime`, `TimeDelta` and `TimeZone`, `time` as `Time`, `pathlib` as `Path`, `secrets` as `Secrets`, `array` as `Array`, `struct` as `Struct`, `collections` as `Counter`, `deque`, `defaultdict`, `OrderedDict`, `namedtuple` and `ChainMap`, `zlib` as `Zlib`, `argparse` as `Argparse`, `logging` as `Logging`, `base64` as `Base64`, `hashlib` as `Hashlib`, `uuid` as `Uuid`, `operator` as `Operator`, `functools` as `Functools`, `sqlite3` as `Sqlite3`, `dataclasses` as `dataclass`, `field`, `KW_ONLY`, `InitVar` and `Dataclasses`, `zoneinfo` as `ZoneInfo`. Part of `asyncio`, its runner, tasks, primitives, queues, streams, servers and subprocesses, is `Async`, and `gzip` as `Gzip`, and `tomllib` as `Tomllib`, and `xml.etree.ElementTree` as `ElementTree`, `email` as `Email`, `html` as `Html`, `shlex` as `Shlex`, `graphlib` as `Graphlib`, and `pprint` as `Pprint`, `http` as `HTTPStatus` and `HTTPMethod`, `colorsys` as `Colorsys`, `calendar` as `Calendar`, `unicodedata` as `Unicodedata`, `difflib` as `Difflib`, `urllib` as `Urllib`, with `parse`, `request`, `error` and `robotparser` as its attributes, and `http` also as `Http`, with `client`, `cookies` and `server` as its attributes, `cmath` as `Cmath`, `copy` as `Copy`, `binascii` as `Binascii`, `mimetypes` as `Mimetypes`, `bz2` as `Bz2`, `lzma` as `Lzma`, `tempfile` as `Tempfile`, `shutil` as `Shutil`, `zipfile` as `Zipfile`, `tarfile` as `Tarfile`, `configparser` as `Configparser`, `contextlib` as `Contextlib`, `io` as `Io`, `filecmp` as `Filecmp`, `quopri` as `Quopri`, `reprlib` as `Reprlib`, `plistlib` as `Plistlib`, `dbm` as `Dbm`, `locale` as `Locale`, `gettext` as `Gettext`, `codecs` as `Codecs`, `pickle` as `Pickle`, `shelve` as `Shelve`, `poplib` as `Poplib`, `smtplib` as `Smtplib`, `imaplib` as `Imaplib`, `ftplib` as `Ftplib`, `socketserver` as `Socketserver`, `xmlrpc` as `Xmlrpc`, `stat` as `Stat`, `getpass` as `Getpass`, `contextvars` as `Contextvars`, `hmac` as `Hmac`, `netrc` as `Netrc`, `compression.zstd` as `Zstd`, `errno` as `Errno`, `keyword` as `Keyword`, `ipaddress` as `Ipaddress`, `sched` as `Sched`, `mailbox` as `Mailbox`, `wave` as `Wave`, `platform` as `Platform`, `traceback` as `Traceback`, `ssl` as `Ssl`, `warnings` as `Warnings`, `timeit` as `Timeit`, `subprocess` as `Subprocess`, `os` as `Os`, `unittest` as `Unittest`, `cmd` as `Cmd`, `stringprep` as `Stringprep`, `pickletools` as `Pickletools`, `linecache` as `Linecache`, `queue` as `Queue`, `atexit` as `Atexit`, `webbrowser` as `Webbrowser`, `mmap` as `Mmap`, `threading` as `Threading`, `signal` as `Signal`, `multiprocessing` as `Multiprocessing`, `sys` as `Sys`, `socket` as `Socket`, `select` as `Select`, `concurrent.futures` as `Concurrent.futures`, `weakref` as `Weakref`, `abc` as `Abc`, `typing` as `Typing`, `fileinput` as `Fileinput`, `selectors` as `Selectors`, `pwd` as `Pwd`, `grp` as `Grp`, `termios` as `Termios`, `tty` as `Tty`, and of `types` its `SimpleNamespace`. The only injected names are `Try`, `With`, `Async`, `AsyncWith`, `Math`, `Random`, `Statistics`, `Json`, `Re`, `Decimal`, `Textwrap`, `String`, `Fraction`, `Heapq`, `Enum`, `IntEnum`, `StrEnum`, `Flag`, `IntFlag`, `auto`, `Itertools`, `Bisect`, `Glob`, `Fnmatch`, `Date`, `Time`, `DateTime`, `TimeDelta`, `TimeZone`, `Secrets`, `Path`, `Counter`, `deque`, `defaultdict`, `OrderedDict`, `namedtuple`, `ChainMap`, `Zlib`, `Csv`, `dataclass`, `field`, `KW_ONLY`, `InitVar`, `Dataclasses`, `Base64`, `Hashlib`, `Uuid`, `ZoneInfo`, `Gzip`, `Tomllib`, `Operator`, `Functools`, `ElementTree`, `Email`, `Logging`, `Sqlite3`, `Html`, `Shlex`, `Graphlib`, `Pprint`, `HTTPStatus`, `HTTPMethod`, `Colorsys`, `Calendar`, `Unicodedata`, `Difflib`, `Urllib`, `Argparse`, `Struct`, `Array`, `Http`, `Cmath`, `Copy`, `Binascii`, `Mimetypes`, `Bz2`, `Lzma`, `Tempfile`, `Shutil`, `Zipfile`, `Tarfile`, `Configparser`, `Contextlib`, `Io`, `Filecmp`, `Quopri`, `Reprlib`, `Plistlib`, `Dbm`, `Locale`, `Gettext`, `Codecs`, `Pickle`, `Shelve`, `Poplib`, `Smtplib`, `Imaplib`, `Ftplib`, `Socketserver`, `Xmlrpc`, `Stat`, `Getpass`, `Contextvars`, `Hmac`, `Netrc`, `Zstd`, `Errno`, `Keyword`, `Ipaddress`, `Sched`, `Mailbox`, `Wave`, `Platform`, `Traceback`, `Ssl`, `Warnings`, `Timeit`, `Subprocess`, `Os`, `Unittest`, `Cmd`, `Stringprep`, `Pickletools`, `Linecache`, `Queue`, `Atexit`, `Webbrowser`, `Mmap`, `Threading`, `Signal`, `Multiprocessing`, `Sys`, `Socket`, `Select`, `Concurrent`, `Weakref`, `Abc`, `Typing`, `Fileinput`, `Selectors`, `Pwd`, `Grp`, `Termios`, `Tty` and `SimpleNamespace`. |
| `import numbers`, `inspect`, `ast`, `wsgiref`, `turtle` | Left out on purpose ([ADR 205](doc/adr/0205-numbers-threading-inspect-wsgiref-and-turtle-stay-out.md)). `numbers` is abstract classes for `isinstance`, which POOP has no use for, even with `Abc`: a number answers the messages it understands. Threads, signals and processes, which ADR 205 left out too, are `Threading`, `Signal` and `Multiprocessing` ([ADRs 227](doc/adr/0227-threading-runs-a-program-s-blocks-on-threads.md), [311](doc/adr/0228-signal-runs-a-block-when-a-signal-arrives.md) and [312](doc/adr/0229-multiprocessing-runs-a-block-in-a-forked-process.md)), weak references are `Weakref` ([ADR 258](doc/adr/0258-weakref-mirrors-python-s-weakref-module.md)), abstract classes are `Abc` ([ADR 269](doc/adr/0269-abc-mirrors-python-s-abc-module.md)), and the names an annotation reads are `Typing` ([ADR 274](doc/adr/0274-typing-mirrors-python-s-typing-module.md)). `inspect` and its neighbours read the interpreter's own objects, which POOP hides. `wsgiref` serves what `Http.server` already serves. `turtle` needs a screen. |
| `exec` / `eval` / `compile`, `globals` / `locals` / `vars`, `breakpoint` | Interpreter escape hatches. |
| `class X(metaclass=M)`, `class X(foo=1)` | A class is built from its bases alone. A parent that must configure its subclasses answers a class-side message instead. |
| `def __getattr__(self, name)`, `__getattribute__`, `__init_subclass__`, `__set_name__` | Python's lookup, creation and descriptor protocols. `def does_not_understand(self, name)` is the one hook: it receives the selector as a `Str` and its answer is the message's. |
| `x: int`, `def f(x: int) -> str` | Not refused, but misleading: every literal becomes a POOP type, so a variable annotated `int` holds POOP's own integer at runtime. Leave annotations out. |

## Banned constructs

This table lists every construct a validator refuses and what to write instead. A row whose right-hand cell gives a reason rather than code is a ban with no substitute. [ADR 9](doc/adr/0009-a-validator-is-activated-only-with-its-substitute-except-definitive-bans.md) says which bans are definitive and why.

| Python | POOP instead, or why there is none | Validator |
|---|---|---|
| `ast.If` | `if/elif/else` looks like control flow; use `x.if_true(block)` / `x.if_false(block)` | `no_if` |
| `ast.IfExp` | Ternary expression `x if cond else y`; use `x.if_true(block)` / `x.if_false(block)` | `no_if` |
| `ast.For` | Loop looks procedural; use `col.do(block)`, `col.map(block)`, recursion | `no_loops` |
| `ast.While` | use `(lambda: cond).while_true(lambda: body)` | `no_loops` |
| `ast.AsyncFor` | `stream.do(lambda x: …).await_()`, or `Async.for_each(stream, lambda x: …).await_()` | `no_loops` |
| `ast.FunctionDef` (direct parent is not a `ClassDef`) | Free function is not a message to any object | `no_free_functions` |
| `ast.AsyncFunctionDef` (direct parent is not a `ClassDef`) | Async variant | `no_free_functions` |
| `print(...)` | `obj.print()` | `no_print` |
| `ast.Assert` | `obj.assert_('message')` (any truthy receiver) | `no_assert` |
| `ast.Raise` | `ExcType.raise_('msg')` | `no_raise` |
| `ast.Try` | `Try(block).except_(ExcType, handler).run()` | `no_try` |
| `ast.TryStar` | `Try(block).except_star(ExcType, handler).run()` | `no_try` |
| `ast.With` | `With(lambda: cm()).do(lambda resource: body)` | `no_with` |
| `ast.AsyncWith` | `AsyncWith(lambda: cm()).do(lambda resource: coroutine).await_()` | `no_with` |
| `ast.BoolOp` with `ast.And` | `x.and_(lambda: y)` | `no_and_or` |
| `ast.BoolOp` with `ast.Or` | `x.or_(lambda: y)` | `no_and_or` |
| `ast.Await` | `x.await_()`, inside an async method | `no_async` |
| `x.await_()` (nearest enclosing function is not an `async def`) | send it directly inside an async method; a block answers the coroutine and the method awaits that answer | `no_misplaced_await` |
| `x.await_(arg)` | `x.await_()` takes no arguments | `no_misplaced_await` |
| `x.await_` (read, not sent) | `x.await_()` | `no_misplaced_await` |
| `def await_(self)` | name the method something else; `await_` is reserved | `no_misplaced_await` |
| `ast.UnaryOp` with `ast.Not` | `x.not_()` | `no_not` |
| `ast.UnaryOp` with `ast.Invert` | `x.bit_invert()` | `no_invert` |
| `ast.Compare` with `ast.Is` | `x.is_none()` or `x.is_identical(other)` | `no_is` |
| `ast.Compare` with `ast.IsNot` | `x.not_none()` or `x.not_identical(other)` | `no_is` |
| `ast.Global` | `global` breaks encapsulation — state lives in instances, not in global scope | `no_global` |
| `ast.Nonlocal` | `nonlocal` manipulates outer scope — use instance variables | `no_global` |
| `ast.Yield` (nearest function is an `async def`) | yield from a method defined with `def`, which answers a generator | `no_yield` |
| `ast.YieldFrom` (nearest function is an `async def`) | yield from a method defined with `def`, which answers a generator | `no_yield` |
| `ast.Yield` / `ast.YieldFrom` (nearest function is a block sent to a loop, a branch or `Try`) | yield from the method itself, as in `yield from xs.filter(block)` | `no_yield` |
| `ast.Name` `staticmethod` / `classmethod` / `property` (not a `decorator_list` entry) | use it as a decorator | `no_class_machinery` |
| `ast.Name` `super` (not the callee of an `ast.Call`) | `super().method(...)` | `no_class_machinery` |
| `super()` (the nearest enclosing function is a `lambda`) | send it from the method and hand the block its answer | `no_class_machinery` |
| `ast.Return` with a value (directly in an `__init__` body) | `__init__` builds the receiver and answers nothing | `no_class_machinery` |
| an `ast.keyword` on `ast.ClassDef` — `class X(foo=1)`, `class X(metaclass=M)`, `class X(**opts)` | a class is built from its bases alone | `no_class_keyword` |
| `ast.FunctionDef` in an `ast.ClassDef` body (named `__getattribute__`, `__getattr__`, `__setattr__`, `__delattr__`, `__dir__`) | `does_not_understand(self, name)` for the messages a class does not answer; `set_attr`, `del_attr`, `dir` already exist | `no_dunder_def` |
| `ast.FunctionDef` in an `ast.ClassDef` body (named `__new__`, `__init_subclass__`, `__class_getitem__`, `__subclasshook__`, `__mro_entries__`) | a class is built from its bases alone | `no_dunder_def` |
| `ast.FunctionDef` in an `ast.ClassDef` body (named `__set_name__`, `__get__`, `__set__`, `__delete__`) | a POOP object is reached by messages, not by descriptors | `no_dunder_def` |
| `ast.FunctionDef` in an `ast.ClassDef` body (named `__await__`) | only a coroutine is awaited; an async method answers one | `no_dunder_def` |
| `ast.AsyncFunctionDef` in an `ast.ClassDef` body (a dunder other than `__call__`, `__aenter__`, `__aexit__`) | define it with `def`: Python calls it without awaiting it | `no_dunder_def` |
| `type X = int`, `class X[T]`, `def m[T](self)`, `type X[T] = …` | none: allowed as written ([ADR 275](doc/adr/0275-generic-classes-and-type-aliases-are-written-as-in-python.md)) | — |
| `ast.Match` | polymorphism + `if_true(block)`/`if_false(block)` | `no_match` |
| `ast.TemplateStr` | an f-string: `f"Hello, {name}"` | `no_fstring` |
| `len(x)` | `x.len()` | `no_len` |
| `abs(x)` | `x.abs()` | `no_abs` |
| `hash(x)` | `x.hash()` | `no_hash` |
| `isinstance(x, T)`, `isinstance(x, (T, U))` | `x.is_instance(T)`, `x.is_instance((T, U))` | `no_isinstance` |
| `repr(x)` | `x.repr()` | `no_repr` |
| `ascii(x)` | `x.ascii()` | `no_ascii` |
| `issubclass(A, B)`, `issubclass(A, (B, C))` | `A.is_subclass(B)`, `A.is_subclass((B, C))` | `no_issubclass` |
| `callable(x)` | `x.callable()` | `no_callable` |
| `id(x)` | `a.is_identical(b)` | `no_id` |
| `all(col)` | `col.all(block)` | `no_all` |
| `any(col)` | `col.any(block)` | `no_any` |
| `min(a, b)` | `a.min(b)` (on `Int`/`Float`) | `no_min`, `no_max` |
| `min(a, b, c, ...)` | `a.min(b, c, ...)` (variadic, on `Int`/`Float`) | `no_min`, `no_max` |
| `min(a, b, key=fn)` | `a.min(b, key=fn)` (keyword-only, on `Int`/`Float`) | `no_min`, `no_max` |
| `min(iterable)` | `iterable.min()` | `no_min`, `no_max` |
| `min(iterable, key=fn)` | `iterable.min(key=fn)` | `no_min`, `no_max` |
| `min(iterable, default=x)` | `iterable.min(default=x)` | `no_min`, `no_max` |
| `bin(n)` | `n.bin()` | `no_bin` |
| `hex(n)` | `n.hex()` | `no_bin` |
| `oct(n)` | `n.oct()` | `no_bin` |
| `chr(n)` | `n.chr()` | `no_chr` |
| `ord(c)` | `c.ord()`, on a `str`, `bytes` or `bytearray` of length one | `no_chr` |
| `divmod(a, b)` | `a.divmod(b)` | `no_divmod` |
| `pow(a, b)` | `a.pow(b)` | `no_pow` |
| `getattr(x, name)` | `x.get_attr(name)` | `no_getattr` |
| `getattr(x, name, default)` | `x.get_attr(name, default)` | `no_getattr` |
| `hasattr(x, s)` | `x.has_attr(s)` | `no_hasattr` |
| `format(x, spec)` | `x.format(spec)` — except on a `Str`, where it is `"{:spec}".format(text)` | `no_format` |
| `iter(col)` | `col.iter()` | `no_iter` |
| `next(it)` | `it.next()` | `no_iter` |
| `next(it, default)` | `it.next(default)` | `no_iter` |
| `aiter(col)` | `col.iter()` | `no_iter` |
| `anext(it)` | `it.next()` | `no_iter` |
| `setattr(obj, name, val)` | `obj.set_attr(name, val)` | `no_setattr` |
| `delattr(obj, name)` | `obj.del_attr(name)` | `no_setattr` |
| `globals()` | scope introspection — state lives in instances | `no_introspection` |
| `locals()` | scope introspection — state lives in instances | `no_introspection` |
| `vars(obj)` | exposes raw Python-native slot values (`_value`, `_items`, `_data`) that are not POOP objects — breaks encapsulation and the "all methods return POOP types" rule; no clean substitute | `no_introspection` |
| `dir(obj)` | `obj.dir()` | `no_dir` |
| `.__dict__` | none — the ban is the decision, as `no_introspection` already argues for `vars` | `no_dunder_attribute` |
| `.__class__` | `obj.class_()` | `no_dunder_attribute` |
| `.__name__` | `Klass.name()` | `no_dunder_attribute` |
| `.__mro__` / `.__bases__` | `Klass.superclass()` | `no_dunder_attribute` |
| `.__len__()` | `obj.len()` | `no_dunder_attribute` |
| `.__contains__(x)` | `col.includes(x)` | `no_dunder_attribute` |
| `.__abs__()` | `n.abs()` | `no_dunder_attribute` |
| `.__hash__()` | `obj.hash()` | `no_dunder_attribute` |
| anything else dunder-shaped | none — it is Python's protocol, not POOP's message surface; the sentence names the scope (`dunder globals`, `dunder class attributes`, `dunder locals`), since a class-body `__slots__ = ("a",)` is no global | `no_dunder_attribute` |
| `__builtins__` | the raw Python builtins **dict**, live and mutable — `__builtins__.clear()` used to run clean through every validator and corrupt the interpreter | `no_dunder_name` |
| `__loader__` / `__spec__` | `BuiltinImporter` / `ModuleSpec` — naked Python natives, and an import surface `no_import` bans | `no_dunder_name` |
| `__name__` / `__package__` / `__debug__` | raw Python `str` / `None` / `bool`, not POOP objects | `no_dunder_name` |
| anything else dunder-shaped | none — it is Python's protocol, not POOP's message surface | `no_dunder_name` |
| `type(x)` | `x.class_name()` or polymorphism | `no_type` |
| `exec(code)` | metaprogramming — not allowed in POOP | `no_exec` |
| `eval(expr)` | metaprogramming — not allowed in POOP | `no_exec` |
| `compile(src, ...)` | metaprogramming — not allowed in POOP | `no_exec` |
| `breakpoint()` | Python-specific debugging — POOP offers no substitute | `no_breakpoint` |
| `help(obj)` | interactive escape hatch (opens the Python pager) exposing wrapper internals — POOP offers no substitute | `no_help` |
| `input(prompt)` | `prompt.input()` (`poop/types/string.py`) | `no_input` |
| `open(path, ...)` | `Path(path).open(...)` (`poop/types/path_.py`) | `no_open` |
| `ast.Import` | The mirrored modules are already in scope and the list is closed (ADR 286), and an import would bind raw CPython values that answer to no POOP message | `no_import` |
| `ast.ImportFrom` | `from os import getcwd` would leak a raw Python callable returning a raw `str` | `no_import` |
| `ast.Name` with `id` starting in `_poop_` | mangled identifier reserved for the runtime — rewriters target it, user code must not | `no_poop_prefix` |
| `ast.Attribute` with `attr` starting in `_poop_` | keeps the runtime helpers reachable for the rewritten AST but invisible to handwritten code | `no_poop_prefix` |
| `ast.arg`, `ast.FunctionDef`, `ast.ClassDef` naming one | a binding is a reference too; the parameter's annotation is walked as well, so `x: _poop_int` is refused like `-> _poop_int` | `no_poop_prefix` |
| `ast.Attribute` (`attr` starts with a single `_`) | send the object a message that answers it; `get_attr` refuses a private name too | `no_private_attribute` |
| `ast.Assign` with target `ast.Name` in the protected set | reassigning a namespace name (`Try = 42`) breaks every later call to `Try(…)` | `no_namespace_shadow` |
| `ast.AnnAssign` with target `ast.Name` in the protected set | annotated form (`Try: int = 42`) — same problem | `no_namespace_shadow` |
| `ast.AugAssign` with target `ast.Name` in the protected set | augmented form (`Try += 1`) — same problem | `no_namespace_shadow` |
| `ast.ClassDef` whose `name` is in the protected set | `class Try: …` binds `Try` at module level, shadows the namespace | `no_namespace_shadow` |
| Unpacking targets (`ast.Tuple` / `ast.List` / `ast.Starred`) holding a protected name | tuple unpacking (`Try, x = 1, 2`) still rebinds the name | `no_namespace_shadow` |
| `def`/`async def`/`lambda` parameters in the protected set | a parameter named after a binding (`def m(self, Try): …`, `lambda Try: …`) shadows it inside the body and fails confusingly | `no_namespace_shadow` |
| rebinding a builtin a transformer rewrites (`str = "x"`, `class KeyError(Object)`, `def m(self, ValueError)`) | rebinding one would silently retarget the interpreter's internals | `no_builtin_shadow` |
| `sum(col)` | `col.sum()` | `no_sum` |
| `sum(col, start)` | `col.sum(start)` | `no_sum` |
| `map(func, col)` | `col.map(block)` returning `Map` (lazy) | `no_map`, `no_filter` |
| `filter(func, col)` | `col.filter(block)` returning `Filter` (lazy) | `no_map`, `no_filter` |
| `round(x)` | `x.round()` | `no_round` |
| `round(x, n)` | `x.round(n)` | `no_round` |
| `sorted(col)` | `col.sorted()` | `no_sorted`, `no_reversed` |
| `sorted(col, key=fn, reverse=True)` | `col.sorted(key=fn, reverse=True)` | `no_sorted`, `no_reversed` |
| `reversed(col)` | `col.reversed()` | `no_sorted`, `no_reversed` |
| `ast.Compare` (op is `ast.In`) | `col.includes(x)` | `no_in` |
| `ast.Compare` (op is `ast.NotIn`) | `col.includes(x).not_()` | `no_in` |
| `ast.Subscript` (no `ast.Slice` involved, `ast.Load`) | `obj.at(key)` | `no_subscript` |
| `ast.Subscript` (no `ast.Slice` involved, `ast.Store`) | `obj.at_put(key, value)` | `no_subscript` |
| `ast.Subscript` (a bare `ast.Slice` or an `ast.Tuple` containing one (extended slices like `obj[i:j, k:l]`), `ast.Load`) | `obj.slice(start, stop)` | `no_subscript` |
| `ast.Subscript` (a slice under `ast.Store`) | `obj.at_put(index, value)`, one element at a time | `no_subscript` |
| `ast.Subscript` (no `ast.Slice` involved, `ast.Del`) | `obj.pop(key)` | `no_subscript` |
| `ast.Subscript` (a slice under `ast.Del`) | `obj.pop(index)`, one element at a time | `no_subscript` |
| `ast.Subscript` in an annotation (`xs: list[int]`, `-> dict[str, int]`, `count: dict[str, int] = {}`) | none: allowed as written ([ADR 273](doc/adr/0273-an-annotation-takes-python-s-own-notation.md)) | — |
| A builtin's name in an annotation (`cls: type`, `kind: type[Shape]`, `-> type`) | none: allowed as written ([ADR 289](doc/adr/0289-a-builtin-s-name-in-an-annotation-is-not-a-read-of-the-builtin.md)) | — |
| `ast.ListComp` / `ast.SetComp` / `ast.DictComp` / `ast.GeneratorExp` | `col.map(block)`, `col.filter(block)` | `no_comprehension` |

## Type reference

These tables list what each type answers, message by message. The reasoning behind each choice is in [`doc/adr/`](doc/adr/).

### A subclass of a class of the standard library

`class Loud(Zipfile.ZipFile)` overrides the messages Python's `zipfile.ZipFile` answers, under their names and with their parameters, and `super()` reaches Python's. Python's class sends itself its own messages, and a program's override is the one that runs: an `open` written by `Loud` is what `write` and `read` use, as in Python. That holds for every class of an injected module ([ADR 334](doc/adr/0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)). An override is handed POOP values and answers one, and what it raises reaches the program as raised. It may also be set later, on one object of a program's class, `parser.error = lambda message: ...`, or on the class ([ADR 336](doc/adr/0336-an-override-may-be-set-on-the-object.md)).

A subclass with an `__init__` of its own keeps its value where Python's class makes it in `__new__`, whatever that `__init__` sends up: `class Release(Date)` is the date `Release(2024, 1, 2)` names, and a `list`, a `dict`, a `set`, a `bytearray`, a `Counter` or a `deque` starts empty ([ADR 366](doc/adr/0366-a-mutable-builtin-s-subclass-starts-empty.md)). A program writes no `__new__`, so an `__init__` that takes its arguments in another order passes them to `super().__init__`.

### The class side (`PoopMeta`)

| Smalltalk message | Method | Behavior |
|---|---|---|
| `Foo name` | `Foo.name()` | the class's name as `Str` |
| `Foo superclass` | `Foo.superclass()` | the superclass **object**, or `none` at the root |
| `Foo respondsTo: #m` | `Foo.has_attr(name)` | `Boolean`; spelled as the instance side, per `CONTRIBUTING`'s naming rule |
| `Foo printNl` | `Foo.print()` | prints the class's name |
| `Foo doesNotUnderstand: #m` | `Foo.does_not_understand(name)` | same hook as `Object`'s |
| `Foo hash` | `Foo.hash()` | `Int` |
| `Foo isNil` / `Foo notNil` | `Foo.is_none()` / `Foo.not_none()` | always `false` / `true` |
| `Foo not` | `Foo.not_()` | always `false` — a class is truthy |
| `Foo printString` | `Foo.repr()` / `Foo.ascii()` | the class's name, matching `print` |
| — | `Foo.callable()` | always `true` |
| — | `Foo.dir()` / `Foo.format(spec)` | `List` of `Str` / `Str` |
| `x class` | `x.class_()` | the class object itself; `class_name()` is now `x.class_().name()` |
| — | `Foo.m`, `Foo.p` | a method or a property read off the class is refused: `Foo does not understand #m — #m asks an instance; send it to one`. `Foo.get_attr("m")` answers a block that takes the receiver |

### `object`

`does_not_understand`, Smalltalk's `doesNotUnderstand:`:

| Smalltalk message | Method | Behavior |
|---|---|---|
| `isNil` | `is_none()` | always `false` for Object |
| `notNil` | `not_none()` | always `true` for Object |
| `not` | `not_()` | `false if bool(self) else true` |
| `class` | `class_name()` | `type(self).__name__` as `Str` |
| `perform:` | `get_attr(name)` | `getattr` with optional default |
| — | `dir()` | sorted `List` of `Str` attribute names (`builtins.dir(self)`) |

A class may define these protocol slots and answers each with POOP values. A wrong answer is refused by its role, as in `A's text must be a str, got an int`. See [ADR 52](doc/adr/0052-native-demanding-protocol-slots-are-adapted-at-class-build.md), [ADR 84](doc/adr/0084-format-and-index-join-the-adapted-protocol-slots.md) and [ADR 331](doc/adr/0331-the-conversion-slots-join-the-adapted-protocol-slots.md).

| Slot | Answers | Asked by |
|---|---|---|
| `__str__` | a `str` | `obj.print()`, `str(obj)` |
| `__repr__` | a `str` | `obj.repr()`, and a collection that shows the object; `obj.print()` too when no class above writes `__str__`, as in Python ([ADR 290](doc/adr/0290-a-class-that-writes-only-repr-prints-it.md)). A class over a builtin that writes only `__str__` keeps the builtin's `repr` ([ADR 311](doc/adr/0311-a-subclass-of-a-builtin-prints-as-python-s-does.md)) |
| `__bool__` | a `bool` | `obj.not_()`, `bool(obj)` |
| `__hash__` | an `int` | `obj.hash()`, a set element, a dict key |
| `__len__` | an `int` that is not negative | `obj.len()` |
| `__length_hint__` | an `int` that is not negative | `Operator.length_hint(obj)` ([ADR 281](doc/adr/0281-length-hint-joins-the-adapted-protocol-slots.md)) |
| `__format__` | a `str`; it receives the spec as a `str` | `obj.format(spec)`, a template field |
| `__index__` | an `int` or a `bool` | a message that reads an integer: `xs.at(obj)`, `range(obj)`, `"ab" * obj`; `int(obj)` and `float(obj)` too when the class writes no `__int__` or `__float__` |
| `__int__` | an `int` or a `bool` | `int(obj)`, `"%d" % obj` |
| `__float__` | a `float` | `float(obj)`, `"%f" % obj`, `Math.sqrt(obj)` |
| `__complex__` | a `complex` | `complex(obj)`, `Cmath.sqrt(obj)` |
| `__bytes__` | a `bytes` | `bytes(obj)`, `b"%b" % obj` |
| `__iter__` | an iterator, such as `xs.iter()` | `list(obj)`, and a message that takes a collection |
| `__eq__`, `__ne__` | any value | `obj == other`, and `other == obj` when `other`'s class does not know `obj`, so `xs.includes(obj)` too ([ADR 296](doc/adr/0296-an-equality-that-does-not-know-the-other-operand-asks-it.md)) |

A class that defines a slot behind a builtin or an operator POOP refuses answers the message the refusal names, unless it defines that message itself ([ADR 287](doc/adr/0287-a-program-s-protocol-methods-answer-the-messages-python-s-builtins-stand-for.md)):

| Slot | Python | POOP |
|---|---|---|
| `__len__`, `__iter__` | `len(obj)`, `iter(obj)` | `obj.len()`, `obj.iter()` |
| `__next__` | `next(obj)`, `next(obj, default)` | `obj.next()`, `obj.next(default)` |
| `__contains__` | `x in obj` | `obj.includes(x)` |
| `__getitem__`, `__setitem__` | `obj[k]`, `obj[k] = v` | `obj.at(k)`, `obj.at_put(k, v)` |
| `__delitem__` | `del obj[k]` | `obj.pop(k)`, answering the entry removed |
| `__getitem__` alone | `list(obj)`, `x in obj`, `obj[a:b]` | `list(obj)`, `obj.includes(x)`, `obj.slice(a, b)`, walked by index as in Python ([ADR 304](doc/adr/0304-a-class-read-by-index-is-walked-and-one-with-keys-is-a-mapping.md)) |
| `__getitem__` and `__len__` | `reversed(obj)` | `obj.reversed()` |
| `keys` and `__getitem__` | `dict(obj)`, `{**obj}` | the same |
| `__neg__`, `__pos__`, `__invert__` | `-obj`, `+obj`, `~obj` | `-obj`, `+obj`, `obj.bit_invert()` |
| `__abs__`, `__round__`, `__reversed__` | `abs(obj)`, `round(obj, n)`, `reversed(obj)` | `obj.abs()`, `obj.round(n)`, `obj.reversed()` |
| `__divmod__`, `__pow__` | `divmod(obj, d)`, `pow(obj, e, m)` | `obj.divmod(d)`, `obj.pow(e, m)` |

An object that is its own iterator answers `iter` with an `iterator` that walks it, so `C().iter().map(…)` works where Python writes `for x in C()`.

### `None`

| Method | `Object` | `NoneClass` |
|---|---|---|
| `is_none()` | `false` | `true` |
| `not_none()` | `true` | `false` |
| `if_none(block)` | does not execute | executes block |
| `if_not_none(block)` | executes passing `self` | does not execute |
| `if_none_if_not_none(none_block, present_block)` | runs `present_block` with `self` | runs `none_block` |
| `if_not_none_if_none(present_block, none_block)` | runs `present_block` with `self` | runs `none_block` |

### `bool`

| Smalltalk message | Method |
|---|---|
| `ifTrue:` / `ifFalse:` | `if_true(block)` / `if_false(block)` |
| `ifTrue:ifFalse:` / `ifFalse:ifTrue:` | `if_true_if_false(t, f)` / `if_false_if_true(f, t)` |
| `and:` / `or:` (lazy) | `and_(block)` / `or_(block)` |
| `not` / `xor:` / `eqv:` | `not_()` / `xor(other)` / `eqv(other)` |
| `&` / `\|` (eager) | `__and__(other)` / `__or__(other)` |
| `assert:` | `assert_(message)` |

`assert_(message)` is answered by every object, not only a `Boolean`: it raises `AssertionError(message)` when the receiver is falsy, and answers the receiver otherwise.

### Blocks

| Smalltalk message | POOP idiom |
|---|---|
| `[cond] whileTrue: [body]` | `(lambda: cond).while_true(lambda: body)` |
| `[cond] whileFalse: [body]` | `(lambda: cond).while_false(lambda: body)` |
| `[block] value` | `(lambda: expr)()` |
| `[block] value: arg` | `(lambda x: expr)(arg)` |
| `dict keysAndValuesDo: [:k :v \| …]` | `d.items().do(lambda k, v: …)` |

### Collection methods

| Smalltalk message | POOP method | Behavior |
|---|---|---|
| `do:` | `do(block)` | visits each element; returns `none` (substitute for `for` loop) |
| `collect:` | `map(block)` | returns `Map` (lazy); materialize via `list(...)`/`tuple(...)`/etc. |
| `select:` | `filter(block)` | returns `Filter` (lazy); same materialization |
| `reject:` | `filter_false(block)` | returns `Filter` (lazy) with the predicate inverted |
| `detect:` / `detect:ifNone:` | `find(block, default=…)` | first element satisfying block, or `default` — POOP `none` when none is given |
| `inject:into:` | `reduce(init, block)` | fold with required initial value; returns accumulated result |
| — | `sum(start=...)` | sum of elements, numbers with no rounding error piling up, as Python's `sum`: `[0.1, 0.2, 0.3].sum()` is `0.6` ([ADR 315](doc/adr/0315-a-sum-of-numbers-is-added-as-python-s-sum-adds-it.md)); `Int(0)` for empty; optional `start` mirrors Python `sum(it, start)` |
| — | `min(key=None, default=...)` | smallest element; mirrors Python `min` |
| — | `max(key=None, default=...)` | largest element; mirrors Python `max` |
| — | `all(block)` | `true` if block holds for every element |
| — | `any(block)` | `true` if block holds for at least one element |
| — | `enumerate(start=Int(0))` | returns an `Enumerate` of `Tuple(Int(i), item)` pairs; a source that is not a collection is refused on construction |
| — | `zip(*others, strict=false)` | returns a `Zip` of `Tuple(...)`; a source that is not a collection is refused on construction; a strict mismatch numbers collections, the receiver being 1, so `a.zip(b)` and `zip(a, b)` report the same position |

A `StopIteration` raised by a block is never read as the end of the collection. A message that runs its block at once (`do`, `all`, `any`, `find`, `reduce`, `sorted`, `min`, `max`) lets it leave as itself, so `Try(lambda: xs.do(lambda x: it.next())).except_(StopIteration, handler).run()` catches the `StopIteration` of an exhausted iterator. A `Map` or a `Filter` answers `RuntimeError: a block ran off the end of an iterator — ask #has_next before #next` when it is walked. See [ADR 82](doc/adr/0082-a-block-s-stopiteration-leaves-an-eager-message-as-itself.md).

### Builtin-mirroring signatures

| Type | Method | Signature | Notes |
|---|---|---|---|
| `Int` | `to_bytes` | `to_bytes(length=Int(1), byteorder=Str("big"), signed=false)` | `signed` is keyword-only, like `int.to_bytes` |
| `Int` | `from_bytes` | `from_bytes(bytes, byteorder=Str("big"), signed=false)` | classmethod; `signed` keyword-only |
| `Float` | `from_number` | `from_number(x)` | classmethod (Python 3.14); `x` an int, bool or float, refused otherwise by `a_number` |
| `Complex` | `from_number` | `from_number(x)` | classmethod (Python 3.14); `x` an int, bool, float or complex; `complex.from_number(1j)` answers `1j` unchanged |
| `ByteArray` | `resize` | `resize(size)` | Python 3.15; in place, answers `none`; a negative size is CPython's `ValueError` |
| `Str` | `format_map` | `format_map(mapping)` | `mapping` a `Dict`, `FrozenDict` or `MappingProxy`, refused otherwise by `a_mapping`; a positional field keeps CPython's `ValueError` |
| `Str` | `maketrans` | `maketrans(x, y=none, z=none)` | staticmethod; one mapping, or two equal-length strings and an optional third to delete; answers a `Dict` |
| `Str` | `translate` | `translate(table)` | `table` a mapping or a `List`/`Tuple`/`Str`, crossed to Python by `translation_table`; a `none` value deletes |
| `Bytes`, `ByteArray` | `maketrans` | `maketrans(frm, to)` | staticmethod; answers `bytes` on both, as CPython does |
| `Bytes`, `ByteArray` | `translate` | `translate(table, delete=b"")` | `table` may be `none`; a table not 256 bytes long is CPython's `ValueError`; `delete` applies before the mapping; a `bytearray` answers a new `bytearray` and is left untouched |
| `List`, `Tuple` | `index` | `index(obj, start=none, stop=none)` | optional search bounds; either may be given alone, as in Python |
| `MemoryView` | `tobytes` | `tobytes(order=Str("C"))` | `order` ∈ `{"C", "F", "A"}` |
| `MemoryView` | `hex` | `hex(sep=none, bytes_per_sep=Int(1))` | mirrors `Bytes.hex`; the one message that shows the contents |
| `MemoryView` | `tolist` | `tolist()` | a `List` of `Int`, one per byte, or of what the `Array` viewed holds; takes no argument, as `memoryview.tolist` does |
| `MemoryView` | `at_put` | `at_put(index, byte)` | writes through to the `bytearray` behind the view, and answers the view; a view of `bytes` refuses |
| `MemoryView` | `readonly` | `readonly` | a `Boolean`: `true` over `bytes`, `false` over `bytearray`; an attribute, as in CPython |
| `Set`, `FrozenSet` | `union`, `intersection`, `difference` | `(*others)` | each operand may be **any iterable** (`List`/`Tuple`/…), not only another set |
| `Set`, `FrozenSet` | `symmetric_difference`, `isdisjoint`, `issubset`, `issuperset` | `(other)` | operand may be any iterable |
| `Set` | `update`, `intersection_update`, `difference_update` | `(*others)` | in-place; operands may be any iterable |
| `Set` | `symmetric_difference_update` | `(other)` | in-place; operand may be any iterable |
| `Dict` | `update` | `update(other=none, **pairs)` | `other` is a `Dict`, a `MappingProxy`, or an iterable of 2-element `(key, value)` pairs — a wrong-length element raises the faithful `ValueError`; both halves are optional, as in `dict.update([E], **F)`, and a keyword wins over the same key in the mapping |

### `range`

| POOP method | Behavior |
|---|---|
| `do(block)` | see collection iterable methods above |
| `map(block)` | transforms → `Map` (lazy) |
| `filter(block)` | filters → `Filter` (lazy) |
| `filter_false(block)` | filters inverse → `Filter` (lazy) |
| `find(block)` | first satisfying, or POOP `none` |
| `iter()` | returns a one-shot `RangeIterator` |
| `len()` | returns `Int`, for a range of any size: `range(10**30).len()` answers where CPython's `len` fails |
| `at(index)` | returns the value at `index` as `Int` |
| `slice(start, stop, step=None)` | slice → `Range` |
| `slice(slice_obj)` | slice via `Slice` value object → `Range` |
| `reversed()` | returns reversed `Range` |
| `includes(value)` | `true` if `value` is in the range |
| `count(value)` | number of occurrences (always `0` or `1`) |
| `index(value)` | position of `value`, or raises `ValueError` (`range has no element equal to 9`) |
| `start` / `stop` / `step` | the underlying `Int` bounds, as attributes |

### `slice`

| Method | Returns | Notes |
|---|---|---|
| `slice(start, stop)` | `Slice` | Two-arg constructor |
| `slice(start, stop, step)` | `Slice` | Three-arg constructor |
| `.start` | `Int` | an attribute |
| `.stop` | `Int` | an attribute |
| `.step` | `Int \| NoneClass` | an attribute; POOP `none` when not set |
| `.indices(length)` | `Tuple(Int, Int, Int)` | Normalised start/stop/step for a sequence of the given length; mirrors Python's `slice.indices()` |

A slice is immutable, hashable, comparable with `==`/`!=` and, by its start, stop and step, with `<`/`<=`/`>`/`>=`, and reusable across collections. `obj.slice(s, stop)`, a slice followed by a bound, is refused. What `obj.slice(...)` answers, by receiver:

| Type | Returns |
|---|---|
| `Str` | `Str` |
| `List` | `List` |
| `Tuple` | `Tuple` |
| `Bytes` | `Bytes` |
| `ByteArray` | `ByteArray` |
| `Range` | `Range` |

### Dict views

| View | iter | set ops | comparison | mapping |
|---|---|---|---|---|
| `DictKeys` | `DictKeyIterator` | `\|`, `&`, `-`, `^` → `Set`; `isdisjoint` | `__eq__`, `__le__`, `__lt__`, `__ge__`, `__gt__` (set semantics) | `mapping` → `MappingProxy` |
| `DictValues` | `DictValueIterator` | none (values may be unhashable) | inherits `Object` identity and hash (Python parity) | `mapping` |
| `DictItems` | `DictItemIterator` (yields `Tuple(k, v)`) | `\|`, `&`, `-`, `^` → `Set` of `Tuple`; `isdisjoint` | full set semantics like `DictKeys` | `mapping` |

### `MappingProxy`

`view.mapping` on the three dict views answers a read-only `MappingProxy` over the dict, as `types.MappingProxyType` does. It answers the read messages (`at`, `get`, `keys`, `values`, `items`, `len`, `includes`, `iter`, `copy`, `reversed`, and `|` answering a `Dict`) and no mutator. It equals a `Dict` or `MappingProxy` with the same items and is unhashable.

### `Ellipsis`

`...` prints as `Ellipsis` and `class_name()` answers `ellipsis`, as `str(...)` and `type(...).__name__` do in CPython.

### Printing

| Message | Behavior |
|---|---|
| `obj.print()` | prints `str(obj)` followed by `\n`; returns `None` |
| `obj.print(end="")` | controls the terminator |
| `obj.print(flush=True)` | forces buffer flush |
| `list.print(sep=", ")` | `List`/`Tuple`: joins elements with `sep` (default `" "`) |
| `"".print()` | prints a blank line |
| a container that holds itself | shows `[...]`, `(...)` or `{...}` where it recurs, as CPython does: `[1, [...]]` |

### `Error`

| Method | Behavior |
|---|---|
| `message()` | returns exception message as `Str` |
| `kind()` | returns the POOP exception class; `kind().name()` for the name as `Str` |
| `cause()` | the error this one was raised from (`raise_from`), or `none` |
| `context()` | the error being handled when this one was raised, or `none` when there was none or it was suppressed |
| `args` | what the exception was built from, as a `Tuple`; assignable, as in Python. An error POOP words itself carries its sentence alone: `{}.at("b")` raises a `KeyError` whose `args` is `("dict has no key 'b'",)`, where Python's is `('b',)` |
| `add_note(text)` | attaches a line that the uncaught report, `Traceback` and `Logging` print under the error; `message()` and `print()` leave it out |

An exception a program built, `ValueError("x")`, answers `args` and `add_note` too. `with_traceback` is refused: POOP has no traceback object ([ADR 328](doc/adr/0328-an-exception-answers-args-and-add-note.md)).

### `Try`

| Message | Method | Behavior |
|---|---|---|
| `[block] on: ExcType do: handler` | `Try(block).except_(ExcType, handler)` | registers a handler; chainable |
| *(Python's `else`)* | `Try(block).else_(block)` | runs only when nothing was raised, with the protected value; chainable |
| `[block] ensure: finallyBlock` | `Try(block).finally_(block)` | sets finally block **and** executes; answers the protected block's value |
| *(terminal)* | `.run()` | executes without finally block; answers the protected block's value |
| *(terminal, in an async method)* | `.await_()` | awaits the block's coroutine inside the guard; a handler or `else_` may answer a value or a coroutine, which is awaited; answers the protected block's value. `Async.run(try_)` and `Async.gather(…, try_)` await a `Try` the same way |

`.run()` and `.finally_()` refuse a block that answers a coroutine: its failure would be raised only when awaited, after the guard is over. A block that answers a `Try` it never ran is refused as a forgotten `.run()`.

### `With`

| Message | Method | Behavior |
|---|---|---|
| `[block] value: aResource` | `With(lambda: cm).do(lambda resource: body)` | acquires resource via `__enter__`, runs body, calls `__exit__`; answers the body's value |

`.do()` refuses a body that answers a coroutine, which would run after the manager exits; `AsyncWith` guards an awaiting body.

### `AsyncWith`

| Message | Method | Behavior |
|---|---|---|
| *(Python's `async with`)* | `AsyncWith(lambda: cm).do(lambda resource: coroutine)` | answers a coroutine; awaiting it enters via `__aenter__`, awaits the body's coroutine, calls `__aexit__`; answers the body's value |

The body must answer a coroutine; `With` is for a body that does not await. `__aexit__` receives what `__exit__` receives in `With`.

### `Async`

| Message | Method | Behavior |
|---|---|---|
| *(Python's `asyncio.run`)* | `Async.run(coroutine)` | runs the coroutine on a new event loop; answers its value |
| `(Delay forSeconds: n) wait` | `Async.sleep(delay, result=none)` | a coroutine that suspends for `delay` seconds and answers `result` |
| *(Python's `asyncio.gather`)* | `Async.gather(*coroutines, return_exceptions=False)` | a coroutine that runs them concurrently and answers a `List` of their values, in order; with `return_exceptions=True` a coroutine that fails answers its error in the list, as in Python ([ADR 310](doc/adr/0310-gather-answers-its-failures-when-asked.md)) |
| `[block] valueWithin: d onTimeout: [...]` | `Async.timeout(delay)` | a `Timeout`, entered with `AsyncWith`; fails a body that outlasts `delay` seconds with `TimeoutError`, raised from a `CancelledError`; the body receives the `Timeout`, which answers `expired()` |

| *(Python's `asyncio.create_task`)* | `Async.create_task(coroutine, *, name=None, eager_start=None)` | a `Task` running the coroutine on the running event loop |
| *(Python's `asyncio.current_task`)* | `Async.current_task()` | the running `Task`, or `None` |
| *(Python's `asyncio.all_tasks`)* | `Async.all_tasks()` | a `set` of the loop's unfinished `Task`s |
| *(Python's `asyncio.wait_for`)* | `Async.wait_for(aw, timeout)` | a coroutine answering what `aw` answers, or failing with `TimeoutError` after `timeout` seconds (`None` waits forever) |
| *(Python's `asyncio.wait`)* | `Async.wait(fs, *, timeout=None, return_when=Async.ALL_COMPLETED)` | a coroutine answering a `tuple` of two `set`s, the done and the pending tasks or futures; refuses a coroutine |
| *(Python's `asyncio.shield`)* | `Async.shield(aw)` | a `Future` that a cancellation of the awaiting task does not pass on to `aw` |
| *(Python's `asyncio.as_completed`)* | `Async.as_completed(fs, *, timeout=None)` | a one-shot `<as_completed>` iterator of coroutines, each answering the next value to finish |
| *(Python's `asyncio.to_thread`)* | `Async.to_thread(block, *args, **kwargs)` ([ADR 270](doc/adr/0270-async-holds-taskgroup-and-to-thread.md)) | a coroutine that runs the block on a thread and answers what it answered |
| *(Python's `asyncio.open_connection`)* | `Async.open_connection(host, port, *, limit=None, ssl=None)` ([ADR 271](doc/adr/0271-async-holds-asyncio-s-streams-and-servers.md)) | a coroutine answering a `tuple` of a `StreamReader` and a `StreamWriter`; `ssl` takes an `Ssl` context |
| *(Python's `asyncio.open_unix_connection`)* | `Async.open_unix_connection(path, *, limit=None)` | the same, over a socket file; `path` is a `str` or a `Path` |
| *(Python's `asyncio.start_server`)* | `Async.start_server(block, host, port, *, limit=None, ssl=None)` | a coroutine answering a `Server`; the block gets each client's reader and writer, and a coroutine it answers runs as a task |
| *(Python's `asyncio.start_unix_server`)* | `Async.start_unix_server(block, path, *, limit=None)` | the same, listening on a socket file |
| *(Python's `asyncio.create_subprocess_exec`)* | `Async.create_subprocess_exec(program, *args, stdin=None, stdout=None, stderr=None, limit=None, **kwds)` ([ADR 272](doc/adr/0272-async-holds-asyncio-s-subprocesses.md)) | a coroutine answering a `Process`; `kwds` are `Popen`'s, as `Subprocess` takes them, and the pipes carry bytes, so `text`, `encoding`, `errors` and `universal_newlines` are refused |
| *(Python's `asyncio.create_subprocess_shell`)* | `Async.create_subprocess_shell(cmd, stdin=None, stdout=None, stderr=None, limit=None, **kwds)` | the same, running `cmd` in the shell |

Attributes of `Async`, as in `asyncio`: the classes below; the constants `FIRST_COMPLETED`, `FIRST_EXCEPTION` and `ALL_COMPLETED`; and the exceptions `CancelledError`, `TimeoutError`, `InvalidStateError`, `QueueEmpty`, `QueueFull`, `QueueShutDown` `BrokenBarrierError` (under `RuntimeError`), `IncompleteReadError` (under `EOFError`, with `partial` and `expected`) and `LimitOverrunError` (with `consumed`), and `subprocess`, which holds `PIPE`, `STDOUT`, `DEVNULL` and `Process`; the exceptions are caught as `except_(Async.QueueEmpty, h)`.

| Class | Built with | Messages and attributes |
|---|---|---|
| `Future` | `Async.Future()`, in a running loop | `result()`, `exception()` (an `Error` or `None`), `done()`, `cancelled()`, `cancel(msg=None)`, `set_result(v)`, `set_exception(e)` (an `Error`, an exception class or an instance), `add_done_callback(lambda future: …)`, `remove_done_callback(block)`; awaited with `.await_()` |
| `Task` | `Async.create_task(c)` or `Async.Task(c)` | a `Future`'s, and `get_name()`, `set_name(v)`, `cancelling()`, `uncancel()` |
| `Lock` | `Async.Lock()` | `acquire()` (a coroutine), `release()`, `locked()`; entered with `AsyncWith` |
| `Event` | `Async.Event()` | `wait()` (a coroutine), `set()`, `clear()`, `is_set()` |
| `Condition` | `Async.Condition(lock=None)` | a `Lock`'s, and `wait()` and `wait_for(lambda: …)` (coroutines), `notify(n=1)`, `notify_all()` |
| `Semaphore`, `BoundedSemaphore` | `Async.Semaphore(value=1)` | a `Lock`'s; a `BoundedSemaphore` refuses a release past its value with `ValueError` |
| `Barrier` | `Async.Barrier(parties)` | `wait()`, `reset()`, `abort()` (coroutines); attributes `parties`, `n_waiting`, `broken`; entered with `AsyncWith`, which hands the body the arrival index |
| `TaskGroup` | `Async.TaskGroup()`, entered with `AsyncWith`, which hands the body the group ([ADR 270](doc/adr/0270-async-holds-taskgroup-and-to-thread.md)) | `create_task(c, *, name=None, eager_start=None)`, answering the `Task`; `cancel()`, which ends the group with no failure; leaving waits for every task, and the failures are raised together as an `ExceptionGroup`, caught with `Try(...).except_star(ValueError, h)` |
| `Queue`, `LifoQueue`, `PriorityQueue` | `Async.Queue(maxsize=0)` | `put(x)`, `get()`, `join()` (coroutines), `put_nowait(x)`, `get_nowait()`, `task_done()`, `qsize()`, `empty()`, `full()`, `shutdown(immediate=False)`; attribute `maxsize` |
| `StreamReader` | `Async.open_connection(…)`, or handed to a server's block ([ADR 271](doc/adr/0271-async-holds-asyncio-s-streams-and-servers.md)) | `read(n=-1)`, `readline()`, `readexactly(n)`, `readuntil(separator=b"\n")` (coroutines answering a `bytes`), `at_eof()`; `do(lambda line: …)` and `Async.for_each(reader, …)` walk its lines, as `async for` does |
| `StreamWriter` | `Async.open_connection(…)`, or handed to a server's block | `write(data)`, `writelines(lines)`, `drain()`, `start_tls(sslcontext, *, server_hostname=None, …)`, `write_eof()`, `can_write_eof()`, `close()`, `is_closing()`, `wait_closed()`, `get_extra_info(name, default=None)`, which answers addresses and the peer's certificate and refuses the transport's own objects |
| `Server` | `Async.start_server(…)`; entered with `AsyncWith`, which closes it on leaving | `close()`, `close_clients()`, `abort_clients()`, `is_serving()`, `start_serving()`, `serve_forever()`, `wait_closed()`; attribute `sockets`, a `tuple` of each socket's address |
| `Process` | `Async.create_subprocess_exec(…)` ([ADR 272](doc/adr/0272-async-holds-asyncio-s-subprocesses.md)) | `wait()`, `communicate(input=None)` (coroutines; `communicate` answers a `tuple` of what the child wrote to `stdout` and `stderr`), `send_signal(sig)`, `terminate()`, `kill()`; attributes `pid`, `returncode`, `stdin` (a `StreamWriter`), `stdout` and `stderr` (`StreamReader`s), each `None` unless it is `Async.subprocess.PIPE` |

`Async` has no instances. Sending an async method answers a `coroutine`, which prints as `<coroutine>` and is awaited once with `.await_()`. A block cannot await, so a loop of awaits, such as a consumer reading a queue, is an async method that sends itself again. `timeout_at`, the event loop and its transports and protocols are not exposed ([ADR 128](doc/adr/0128-async-exposes-tasks-primitives-and-queues.md)); `StreamReader`, `StreamWriter` and `Server` have no constructor, as Python's are made by the functions above, and an `OSError` from the network is raised as its mirror ([ADR 271](doc/adr/0271-async-holds-asyncio-s-streams-and-servers.md)). `Process` has no constructor either, and a program that cannot be found raises `FileNotFoundError` ([ADR 272](doc/adr/0272-async-holds-asyncio-s-subprocesses.md)).

### `Math`

Python's `math` module, as a class with no instances ([ADR 94](doc/adr/0094-math-is-an-injected-class-mirroring-the-math-module.md), [ADR 247](doc/adr/0247-math-and-statistics-take-decimals-and-fractions.md)).

| Python | POOP | Answers |
|---|---|---|
| `math.pi`, `math.e`, `math.tau`, `math.inf`, `math.nan` | `Math.pi`, `Math.e`, `Math.tau`, `Math.inf`, `Math.nan` | a `float` attribute; reassigning one is refused |
| `math.sqrt(x)`, `math.log(x, base)`, `math.sin(x)`, … | `Math.sqrt(x)`, `Math.log(x, base)`, `Math.sin(x)`, … | every public function of `math` but the `integer` namespace, with `math`'s parameters; a `float`, an `int`, a `bool` or a `tuple`, as `math` answers |
| `math.fsum(xs)`, `math.prod(xs, start=1)`, `math.dist(p, q)`, `math.sumprod(p, q)` | the same, on `Math` | any collection of numbers: `Math.fsum([0.1, 0.2, 0.3])` is `0.6`; `prod` and `sumprod` also take objects whose class defines `__mul__` or `__rmul__` |
| `math.floor(Fraction(7, 2))`, `math.sqrt(Decimal("2"))` | the same, on `Math` | a `Decimal` and a `Fraction` are real numbers, as in Python: `Math.floor(Fraction(7, 2))` is `3`, `Math.prod([Fraction(1, 2), Fraction(2, 3)])` is `1/3` |
| `math.isclose(a, b, rel_tol=…, abs_tol=…)` | `Math.isclose(a, b, rel_tol=…, abs_tol=…)` | a `Boolean`; the tolerances are keyword-only, as in Python |

A wrong kind of argument is refused in POOP's words: `Math.sqrt("2")` answers `#sqrt expects a real number, got a str`, `Math.factorial(5.0)` answers `#factorial's n must be an int, got a float`. A value outside a function's domain raises `math`'s own exception and sentence: `Math.sqrt(-1)` is `ValueError: expected a nonnegative input, got -1.0`, `Math.exp(1000)` is `OverflowError: math range error`. `isqrt`, `factorial`, `comb` and `perm` word a negative argument themselves, since CPython's sentence spells a call: `#isqrt needs a non-negative argument, got -1`.

`Math.ceil(x)`, `Math.floor(x)`, `Math.trunc(x)` answer what `x.ceil()`, `x.floor()` and `x.trunc()` answer, or what `x`'s own `__ceil__`, `__floor__` or `__trunc__` does where a program's class writes one.

A number answers only what Python's own `int` or `float` answers. `int` has no `factorial` method and `float` no `isnan`, so these twelve are `Math`'s alone, and a number sent one names the line to write instead: `(5).factorial()` answers `int does not understand #factorial — it is a Math function: Math.factorial(5)`.

| Was | Now |
|---|---|
| `n.isqrt()`, `n.factorial()` | `Math.isqrt(n)`, `Math.factorial(n)` |
| `n.gcd(*others)`, `n.lcm(*others)` | `Math.gcd(n, *others)`, `Math.lcm(n, *others)` |
| `n.comb(k)`, `n.perm(k)` | `Math.comb(n, k)`, `Math.perm(n, k)` |
| `x.isnan()`, `x.isinf()`, `x.isfinite()` | `Math.isnan(x)`, `Math.isinf(x)`, `Math.isfinite(x)` |
| `x.isnormal()`, `x.issubnormal()`, `x.signbit()` | `Math.isnormal(x)`, `Math.issubnormal(x)`, `Math.signbit(x)` |

### `Random`

Python's `random` module, as a class with no instances ([ADR 95](doc/adr/0095-random-is-an-injected-class-mirroring-the-random-module.md)). Its functions draw from one generator private to POOP: `Random.seed(a)` makes the draws repeatable and leaves Python's own `random` state alone.

| Python | POOP | Answers |
|---|---|---|
| `random.seed(a)`, `random.getstate()`, `random.setstate(s)` | `Random.seed(a)`, `Random.getstate()`, `Random.setstate(s)` | `None`; the state is a `tuple` `setstate` takes back |
| `random.random()`, `random.uniform(a, b)`, `random.gauss()`, … | the same, on `Random` | a `float`; every distribution with `random`'s parameters and defaults |
| `random.randint(a, b)`, `random.randrange(start, stop, step)`, `random.getrandbits(k)`, `random.binomialvariate(n, p)` | the same, on `Random` | an `int` |
| `random.randbytes(n)` | `Random.randbytes(n)` | a `bytes` |
| `random.choice(seq)` | `Random.choice(seq)` | an element of any sequence, as a `list`, a `tuple`, a `str`, a `deque` or a `range`; from a `list` or `tuple`, the element itself |
| `random.choices(population, weights, *, cum_weights, k)`, `random.sample(population, k, *, counts)` | the same, on `Random` | a `list` |
| `random.shuffle(xs)` | `Random.shuffle(xs)` | `None`; reorders a `list` or a `bytearray` in place |

A real number is an `int`, a `float`, a `bool` or a `Fraction`, as in Python, which refuses a `Decimal` here, and a population is any sequence ([ADR 340](doc/adr/0340-an-argument-takes-every-kind-python-takes.md)). A wrong kind of argument is refused in POOP's words: `Random.randint(1.5, 6)` answers `#randint's a must be an int, got a float`, `Random.choice({1, 2})` answers `#choice expects a sequence, got a set`. A wrong value raises `random`'s own exception and sentence: `Random.choice([])` is `IndexError: Cannot choose from an empty sequence`. An empty range and a zero step are worded by POOP, since CPython's sentence spells a call: `Random.randint(5, 4)` is `ValueError: #randint's range is empty: 5 to 4`.

`random.Random(seed)` is `Random.Random(seed)`, and `random.SystemRandom()` is `Random.SystemRandom()`: each is a generator a program holds, and answers every function above as a message, drawn from its own state. A `SystemRandom` draws from the operating system's source, so `seed` does nothing and `getstate` and `setstate` raise `NotImplementedError`, as Python's do ([ADR 295](doc/adr/0295-random-random-and-systemrandom-are-generators-a-program-holds.md)). A program subclasses either, as Python's: one that overrides `random` or `getrandbits` draws every other value from it ([ADR 303](doc/adr/0303-what-a-subclass-overrides-is-what-its-module-uses.md)).

### `Statistics`

Python's `statistics` module, as a class with no instances ([ADR 96](doc/adr/0096-statistics-is-an-injected-class-mirroring-the-statistics-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `statistics.mean(xs)`, `median(xs)`, `stdev(xs)`, `variance(xs, xbar)`, … | `Statistics.mean(xs)`, `Statistics.median(xs)`, … | every function of `statistics`, with its parameters, over any collection of real numbers, a `Decimal` and a `Fraction` included; an `int`, a `float`, a `Decimal` or a `Fraction`, as `statistics` answers: `Statistics.mean([Decimal("1.5"), Decimal("2.5")])` is the `Decimal` `2` ([ADR 247](doc/adr/0247-math-and-statistics-take-decimals-and-fractions.md)) |
| `statistics.mode(xs)`, `multimode(xs)`, `median_low(xs)`, `median_high(xs)` | the same, on `Statistics` | any elements, as in Python: `Statistics.mode(["red", "blue", "red"])` is `red`; `median` and `quantiles` take any that add and divide by an `int` too: `Statistics.median([TimeDelta(1), TimeDelta(3)])` is `TimeDelta(2)` |
| `statistics.quantiles(xs, n=10, method="inclusive")` | `Statistics.quantiles(xs, n=10, method="inclusive")` | a `list` of `float`s, or of what the elements are when they are not numbers; `n` and `method` are keyword-only, as in Python |
| `fit = statistics.linear_regression(x, y)`, `fit.slope` | `fit = Statistics.linear_regression(x, y)`, `fit.slope` | a `LinearRegression`, a `tuple` that takes apart as `slope, intercept = fit` |
| `statistics.kde(xs, h=1)(x)`, `statistics.kde_random(xs, h=1, seed=7)()` | `Statistics.kde(xs, h=1)(x)`, `Statistics.kde_random(xs, h=1, seed=7)()` | a block, called as Python's function is |
| `statistics.NormalDist(mu, sigma)`, `NormalDist.from_samples(xs)` | `Statistics.NormalDist(mu, sigma)`, `Statistics.NormalDist.from_samples(xs)` | a `NormalDist`; `d.mean`, `d.median`, `d.mode`, `d.stdev` and `d.variance` are attributes, as in Python; `pdf`, `cdf`, `inv_cdf`, `zscore`, `overlap`, `quantiles` and `samples` are messages; `+`, `-`, `*`, `/` and `==` work as in Python, and `-d` is `d.negated()` |
| `except statistics.StatisticsError` | `except_(Statistics.StatisticsError, …)` | a `ValueError`: `except_(ValueError, …)` catches it too; `msg`, `doc`, `pos`, `lineno`, `colno` |

A wrong kind of argument is refused in POOP's words: `Statistics.mean([1, "2"])` answers `#mean expects a real number, got a str`. A wrong value raises `StatisticsError` with `statistics`'s own sentence: `Statistics.mean([])` is `StatisticsError: mean requires at least one data point`.

### `Json`

Python's `json` module, as a class with no instances ([ADR 100](doc/adr/0100-json-is-an-injected-class-mirroring-the-json-module.md), [ADR 246](doc/adr/0246-json-writes-files-and-takes-a-program-s-coder.md)).

| Python | POOP | Answers |
|---|---|---|
| `json.dumps(obj, *, skipkeys, ensure_ascii, check_circular, allow_nan, cls, indent, separators, default, sort_keys, **kw)` | the same, on `Json` | a `str`; `obj` is made of `dict`, `frozendict`, `list`, `tuple`, `str`, `int`, `float`, `bool` and `None` |
| `json.loads(s, *, cls, object_hook, parse_float, parse_int, parse_constant, object_pairs_hook, array_hook, **kw)` | the same, on `Json` | POOP values: a `dict`, `list`, `str`, `int`, `float`, `bool` or `None`; `s` is a `str`, `bytes` or `bytearray` |
| `json.dump(obj, fp, …)`, `json.load(fp, …)` | the same, on `Json` | `dump` sends each piece of text to `fp` as `write`; `load` decodes what `fp.read()` answers; `fp` is a `File`, an `Io.StringIO` or any object that answers the message |
| `json.JSONEncoder(…)`, `json.JSONDecoder(…)` | `Json.JSONEncoder(…)`, `Json.JSONDecoder(…)` | an encoder that answers `default`, `encode` and `iterencode`, a decoder that answers `decode` and `raw_decode`; `class MyEncoder(Json.JSONEncoder)` and `cls=MyEncoder`, as in Python |
| `default=f`, `object_hook=f`, … | `default=lambda o: …`, `object_hook=lambda d: …`, … | a block that receives and answers POOP values |
| `except json.JSONDecodeError` | `except_(Json.JSONDecodeError, …)` | a `ValueError`: `except_(ValueError, …)` catches it too |

A wrong kind of argument is refused in POOP's words: `Json.dumps([1], indent=1.5)` answers `#dumps's indent must be none, an int or a str, got a float`. A value with no JSON form raises `json`'s own sentence, naming the POOP type: `Json.dumps({1, 2})` is `TypeError: Object of type set is not JSON serializable`. A malformed text raises `Json.JSONDecodeError` with `json`'s sentence; it is a `ValueError`, so `except_(ValueError, …)` catches it too, as in Python. A list that holds itself is refused with `Circular reference detected`; with `check_circular=False` it is walked until a `RecursionError`, as in Python ([ADR 213](doc/adr/0213-json-checks-a-cycle-only-when-check-circular-asks.md)).

With `cls=`, `Json` builds the class with the options as POOP values and sends it `encode` or `decode`, as Python does, so `class MoneyEncoder(Json.JSONEncoder)` that answers `default` encodes the program's own values. `encode` joins what `iterencode` answers and `decode` asks `raw_decode`, so an override of either is used. `iterencode` answers an iterator printed as `<iterencode>`, where Python answers a generator.

### `Re`

Python's `re` module, as a class with no instances ([ADR 99](doc/adr/0099-re-is-an-injected-class-mirroring-the-re-module.md)). What it answers are POOP types with the methods of Python's `re.Pattern` and `re.Match`. Nothing is added to `str` or `bytes`, since Python's have no regular-expression method.

| Python | POOP | Answers |
|---|---|---|
| `re.IGNORECASE`, `re.I`, `re.MULTILINE`, … | `Re.IGNORECASE`, `Re.I`, `Re.MULTILINE`, … | an `int` attribute; every flag under its long and short name |
| `re.compile(p, flags)` | `Re.compile(p, flags)` | a `Pattern` |
| `re.search`, `re.match`, `re.prefixmatch`, `re.fullmatch` | the same, on `Re` | a `Match`, or `None` |
| `re.findall(p, s)`, `re.split(p, s, maxsplit=0)` | `Re.findall(p, s)`, `Re.split(p, s, maxsplit=0)` | a `list`; `maxsplit` and `flags` by keyword only |
| `re.finditer(p, s)` | `Re.finditer(p, s)` | a lazy `callable_iterator` of `Match`es |
| `re.sub(p, repl, s, count=0)`, `re.subn(...)` | the same, on `Re` | a `str`, or a `tuple` of it and the count; `repl` may be a block that takes the `Match`, and an answer of `None` puts nothing in its place; `count` and `flags` by keyword only |
| `re.escape(p)`, `re.purge()` | `Re.escape(p)`, `Re.purge()` | a `str`; `None` |
| `p.pattern`, `p.flags`, `p.groups`, `p.groupindex` | the same | attributes, as in Python |
| `m.pos`, `m.endpos`, `m.lastindex`, `m.lastgroup`, `m.re`, `m.string` | the same | attributes, as in Python; `string` is the very value searched |
| `m[g]` | `m.at(g)` | the group's text |
| `re.PatternError`, `re.error` | `Re.PatternError`, `Re.error` | the exception an invalid pattern raises |

A wrong kind of argument is refused in POOP's words: `Re.search("a", 5)` answers `#search's string must be a str or a bytes-like object, got an int`. A wrong value raises `re`'s own exception and sentence: `Re.compile("(")` is `PatternError: missing ), unterminated subpattern at position 0`, `m.group(3)` is `IndexError: no such group`.

`re.RegexFlag` and `re.Scanner` have no POOP form: a flag is a plain `int`, and `Scanner` is undocumented.

### `Decimal`

Python's `decimal.Decimal`, whose class also carries the `decimal` module ([ADR 97](doc/adr/0097-decimal-is-the-decimal-type-and-carries-the-decimal-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `Decimal("1.10")`, `Decimal(5)`, `Decimal((0, (1, 4), -1))` | the same | a `Decimal`; invalid text raises `Decimal.InvalidOperation`: `'abc' is not a valid Decimal` |
| `d.quantize(exp, rounding=…)`, `d.sqrt()`, `d.is_nan()`, … | the same, as messages | every method of Python's `Decimal`, with its parameters |
| `-d`, `abs(d)`, `round(d, n)`, `divmod(d, e)`, `pow(d, e, m)`, `math.floor(d)` | `d.negated()`, `d.abs()`, `d.round(n)`, `d.divmod(e)`, `d.pow(e, m)`, `d.floor()` | as the builtins answer; `int(d)` and `float(d)` convert |
| `d + 1`, `1 + d`, `d * True` | the same | a `Decimal`; with a `float` operand, a `TypeError`, as in Python |
| `d == 0.5`, `d < 2` | the same | compared exactly against any `int`, `bool`, `float` or `Decimal` |
| `decimal.ROUND_HALF_UP`, `decimal.MAX_PREC`, … | `Decimal.ROUND_HALF_UP`, `Decimal.MAX_PREC`, … | attributes |
| `getcontext()`, `setcontext(ctx)`, `Context(prec=6)`, `DefaultContext` | `Decimal.getcontext()`, `Decimal.setcontext(ctx)`, `Decimal.Context(prec=6)`, `Decimal.DefaultContext` | a `Context` |
| `with localcontext(prec=3) as ctx:` | `With(lambda: Decimal.localcontext(prec=3)).do(lambda ctx: …)` | the body receives the local `Context` |
| `ctx.prec = 6`, `ctx.rounding` | the same | the six settings are attributes, as in Python; a wrong kind answers `prec must be an int, got a str` |
| `ctx.traps[Inexact] = True`, `ctx.flags[Inexact]` | `ctx.traps.at_put(Decimal.Inexact, True)`, `ctx.flags.at(Decimal.Inexact)` | a `SignalDict`, live on its context and walked by its signals |
| `ctx.divide(a, b)`, `ctx.power(a, b)`, … | the same | every method of Python's `Context` |
| `except InvalidOperation:`, `except DivisionByZero:` | `except_(Decimal.InvalidOperation, …)`, `except_(Decimal.DivisionByZero, …)` | the fourteen signals, in Python's tree: `except_(ZeroDivisionError, …)` catches `Decimal(1) / 0` too |

A signal's message says what happened instead of listing class objects: `Decimal(1) / 0` raises `DivisionByZero: division by zero`, `Decimal(0) / 0` raises `InvalidOperation: zero divided by zero is undefined`. `as_tuple()` answers Python's named tuple, `DecimalTuple(sign=0, digits=(1, 1), exponent=-1)`, whose fields are attributes ([ADR 320](doc/adr/0320-isocalendar-and-as-tuple-answer-named-tuples.md)). `DecimalTuple` itself is not a name of `Decimal`.

### `Textwrap`

Python's `textwrap` module, as a class with no instances ([ADR 104](doc/adr/0104-textwrap-is-an-injected-class-mirroring-the-textwrap-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `textwrap.wrap(text, 20)`, `wrap(text, width=20, max_lines=2)` | `Textwrap.wrap(text, 20)`, `Textwrap.wrap(text, width=20, max_lines=2)` | a `list` of `str`s; every `TextWrapper` setting is a keyword, as in Python |
| `textwrap.fill(text, width=20, initial_indent="* ")` | `Textwrap.fill(text, width=20, initial_indent="* ")` | a `str` |
| `textwrap.shorten(text, width=40, placeholder="...")` | `Textwrap.shorten(text, width=40, placeholder="...")` | a `str` of one line |
| `textwrap.dedent(text)` | `Textwrap.dedent(text)` | a `str` |
| `textwrap.indent(text, "> ", lambda line: line.strip())` | `Textwrap.indent(text, "> ", lambda line: line.strip())` | a `str`; the predicate is a block that receives each line |
| `w = textwrap.TextWrapper(width=20)`, `w.wrap(text)`, `w.fill(text)` | `w = Textwrap.TextWrapper(width=20)`, `w.wrap(text)`, `w.fill(text)` | a `TextWrapper`; its settings are attributes, `w.width`, `w.max_lines`, …, read and assigned as in Python (`w.width = 40`) |
| `w.width = 40` | `w = Textwrap.TextWrapper(width=40)` | a setting is not reassigned: a different setting is a new wrapper |

A wrong kind of argument is refused in POOP's words: `Textwrap.wrap(5)` answers `#wrap expects a str, got an int`, and `Textwrap.fill("a", tab_size=4)` answers `#fill has no setting named tab_size`. A wrong value raises `ValueError` with `textwrap`'s own sentence: `Textwrap.wrap("a", 0)` is `invalid width 0 (must be > 0)`.

### `String`

Python's `string` module, as a class with no instances ([ADR 102](doc/adr/0102-string-is-an-injected-class-mirroring-the-string-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `string.ascii_letters`, `digits`, `punctuation`, `whitespace`, … | `String.ascii_letters`, `String.digits`, … | the nine constants, attributes holding Python's `str` |
| `string.capwords(s, sep=None)` | `String.capwords(s, sep=None)` | a `str` |
| `t = string.Template(s)`, `t.template` | `t = String.Template(s)`, `t.template` | a `Template`, whose text may be assigned |
| `t.substitute(mapping, **kws)`, `t.safe_substitute(mapping, **kws)` | the same, on the `Template` | a `str`; a placeholder no value names is `KeyError: the template asks for 'what', which no argument named: who` |
| `t.is_valid()`, `t.get_identifiers()` | the same | a `bool`, a `list` of `str` |
| `class P(string.Template): delimiter = "%"` | `class P(String.Template): delimiter = "%"` | `delimiter`, `idpattern`, `braceidpattern`, `flags` and `pattern` are class attributes, changed in a subclass's body as in Python; `pattern` is a compiled `Re.Pattern`, written in a body as a `str` or a `Pattern`, and `flags` an `int`, as `Re`'s flags are |
| `string.Formatter().format(s, *args, **kwargs)`, `vformat(s, args, kwargs)` | `String.Formatter().format(s, *args, **kwargs)`, `vformat(s, args, kwargs)` | a `str`, as `s.format(...)` answers |
| `parse`, `get_field`, `get_value`, `check_unused_args`, `format_field`, `convert_field` | the same messages, overridden in a subclass as in Python | what Python's methods answer, as POOP values; `vformat` sends each to the receiver, so an override answers where Python's would |

A field that reaches an attribute or an item is refused by `Formatter` as by `str.format`: `String.Formatter().format("{0.real}", 1)` is `ValueError: {0.real} is forbidden — …`. A wrong kind of argument is refused in POOP's words: `String.capwords(1)` answers `#capwords expects a str, got an int`.

### `Fraction`

Python's `fractions.Fraction`, the whole of the `fractions` module ([ADR 98](doc/adr/0098-fraction-is-the-fractions-type.md)).

| Python | POOP | Answers |
|---|---|---|
| `Fraction(3, 4)`, `Fraction("3/4")`, `Fraction(0.5)`, `Fraction(Decimal("1.25"))` | the same | a `Fraction`; `Fraction("abc")` is `ValueError: 'abc' is not a valid Fraction`, `Fraction(1, 0)` is `ZeroDivisionError: a Fraction's denominator cannot be zero` |
| `Fraction.from_float(f)`, `Fraction.from_decimal(d)`, `Fraction.from_number(x)` | the same | a `Fraction` |
| `f.numerator`, `f.denominator`, `f.real`, `f.imag` | the same | attributes, as on `int` |
| `f.limit_denominator(n)`, `f.is_integer()`, `f.as_integer_ratio()` | the same | as in Python |
| `-f`, `abs(f)`, `round(f, n)`, `divmod(f, g)`, `math.floor(f)` | `f.negated()`, `f.abs()`, `f.round(n)`, `f.divmod(g)`, `f.floor()` | as the builtins answer; `int(f)` and `float(f)` convert |
| `f + 1`, `f + 0.5`, `f + 1j` | the same | a `Fraction` with an `int` or a `bool`, a `float` with a `float`, a `complex` with a `complex`; a `Decimal` operand is a `TypeError`, as in Python, and so it is for a `complex` ([ADR 313](doc/adr/0313-a-complex-computes-with-a-real-operand-as-it-is.md)) |
| `f == 0.75`, `f < 1` | the same | compared exactly against any `int`, `bool`, `float`, `Decimal` or `Fraction` |

### `Enum`, `IntEnum`, `StrEnum`, `Flag`, `IntFlag` and `auto`

Python's `enum` module, as the six names a program imports from it ([ADR 103](doc/adr/0103-enum-is-injected-as-the-six-names-a-program-imports-from-it.md)). Each is a real `enum` class, so lookup by value, aliases, `auto()` and the `Flag` algebra are Python's.

| Python | POOP | Answers |
|---|---|---|
| `class Color(Enum): RED = auto()` | the same | an enum; `auto()` counts from 1, and in a `StrEnum` is the member's name, lowered |
| `Color.RED.name`, `Color.RED.value` | the same | attributes: a `str`, and the value the class body wrote |
| `str(Color.RED)`, `repr(Color.RED)` | `Color.RED.print()`, `Color.RED.repr()` | `Color.RED` for both; an `IntEnum`, `StrEnum` or `IntFlag` member prints as its value |
| `Color(1)` | the same | the member holding `1`; a value no member holds raises `ValueError: 5 is not a valid Color`. `Planet((3, 4))` and `Planet(3, 4)` find the member of a `tuple` |
| `class Color(str, Enum): RED = "r"` | the same | a member that is a `str` too, `Color.RED == "r"`, and prints as `Color.RED`; so with `int`, `float` or any other type of value ([ADR 306](doc/adr/0306-an-enum-mixes-in-a-type-of-value-and-is-found-by-a-tuple.md)) |
| `class Day(date, Enum): FIRST = 2020, 1, 1` | `class Day(Date, Enum): FIRST = 2020, 1, 1` | a member that is a `Date` too, whose value is `Date(2020, 1, 1)`; so with `Decimal`, `Counter` or any other class of the library, and with a dataclass |
| `_generate_next_value_`, `_missing_` | the same | the hooks `auto()` and a failed lookup call, handed POOP values |
| `self._add_alias_("name")`, `self._add_value_alias_(value)` | the same | another name or value that finds the member, given in the enum's `__init__` |
| `Color["RED"]` | `Color.at("RED")` | the member, aliases included; a missing name raises `KeyError` |
| `len(Color)`, `list(Color)`, `for c in Color:` | `Color.len()`, `Color.list()`, `Color.do(lambda c: …)`, `Color.iter()` | the canonical members, in definition order |
| `x in Color` | `Color.includes(x)` | a member, or a value a member holds; `contains` answers the same ([ADR 288](doc/adr/0288-an-enum-and-a-flag-answer-includes.md)) |
| `Color.__members__` | `Color.members()` | the names, aliases included, as a `list` of `str`s |
| `Prio.HIGH + 1`, `Mode.READ.upper()` | the same | an `IntEnum` or `IntFlag` member is an `int`, a `StrEnum` member a `str` |
| `Perm.R \| Perm.W`, `&`, `^` | the same | a `Flag`, printed as `Perm.R\|W` |
| `Bits.A & 3`, `Bits(-1)`, `~Bits.A` | `Bits.A & 3`, `Bits(-1)`, `Bits.A.bit_invert()` | an `IntFlag` member: `&`, `\|` and `^` with an `int` answer one, and a negative number is the bits it names, `3` for two members ([ADR 279](doc/adr/0279-an-int-flag-combines-with-an-int-as-python-s-does.md)) |
| `Perm.R in flags`, `len(flags)`, `for p in flags:`, `~flags` | `flags.includes(Perm.R)`, `flags.len()`, `flags.do(lambda p: …)`, `flags.bit_invert()` | the canonical members `flags` combines |
| `[c.name for c in Color]`, `sorted(Color, key=…)`, `reversed(Color)`, `any(… for p in flags)` | `Color.map(lambda c: c.name)`, `Color.sorted(key=…)`, `Color.reversed()`, `flags.any(lambda p: …)` | an enum and a flag answer the collection protocol; a member under a message's name stands in front of it ([ADR 344](doc/adr/0344-an-enum-and-a-flag-answer-the-collection-protocol.md)) |
| `Enum("Color", "RED GREEN")`, `Enum("Level", "LOW HIGH", type=int)` | the same | an enum built from a `str`, a `list` of names, any iterable of `(name, value)` pairs (`zip(names, values)`), or a `dict`; `type` is a class its members extend |
| `@unique`, `@verify(UNIQUE, CONTINUOUS)` | `@Enum.unique`, `@Enum.verify(Enum.UNIQUE, Enum.CONTINUOUS)` | the enum, or a `ValueError` naming its aliases, the values it skips or, for `Enum.NAMED_FLAGS`, the bits no member names; `Enum.EnumCheck` holds the three checks ([ADR 357](doc/adr/0357-enum-answers-unique-verify-member-and-nonmember.md)) |
| `LIMIT = nonmember(10)`, `@member` over a `def` or a class | `LIMIT = Enum.nonmember(10)`, `@Enum.member` | a value of the class body that is no member, or a method or a class that is one |
| `Flag("F", "A B", boundary=CONFORM)` | `Flag("F", "A B", boundary=Enum.CONFORM)` | a flag that drops the bits no member names; `Enum.STRICT` refuses them, `Enum.EJECT` answers an `int` and `Enum.KEEP` keeps them ([ADR 358](doc/adr/0358-enum-answers-the-boundary-of-a-flag-and-its-values.md)) |
| `class F(Flag, boundary=CONFORM)` | `class F(Flag("Base", [], boundary=Enum.CONFORM))` | the same boundary, from a base with no members: `no_class_keyword` refuses the class keyword |
| `show_flag_values(flags)` | `Enum.show_flag_values(flags)` | the powers of two a flag or an `int` is made of, as a `list` |
| `@global_enum` | none | it binds each member as a global, and a program binds its own names: `NORTH = Compass.NORTH` |

### `Heapq`

Python's `heapq` module, as a class with no instances ([ADR 106](doc/adr/0106-heapq-is-an-injected-class-mirroring-the-heapq-module.md)). Nothing is added to `list`, since Python's has no heap method.

| Python | POOP | Answers |
|---|---|---|
| `heapq.heappush(heap, x)`, `heapq.heapify(xs)` | `Heapq.heappush(heap, x)`, `Heapq.heapify(xs)` | `None`; the `list` is changed in place |
| `heapq.heappop(heap)`, `heapreplace(heap, x)`, `heappushpop(heap, x)` | the same, on `Heapq` | the element taken out of the `list` |
| `heapq.heappush_max(heap, x)`, `heappop_max(heap)`, `heapify_max(xs)`, … | the same, on `Heapq` | the max-heap twins, as above |
| `heapq.nlargest(n, xs, key=f)`, `nsmallest(n, xs, key=f)` | `Heapq.nlargest(n, xs, key=lambda x: …)`, … | a `list`; `xs` is any collection |
| `heapq.merge(*xs, key=f, reverse=False)` | `Heapq.merge(*xs, key=lambda x: …, reverse=False)` | a lazy `merge` iterator; `list(…)` collects it |

A wrong kind of argument is refused in POOP's words: `Heapq.heappush((1, 2), 3)` answers `#heappush expects a list, got a tuple`. An empty heap raises `heapq`'s own exception and sentence: `Heapq.heappop([])` is `IndexError: index out of range`. Elements that do not order among themselves are refused as `list.sort` refuses them: `Heapq.heapify([1, "a"])` is `TypeError: int does not understand #< with a str`.

### `Itertools`

Python's `itertools` module, as a class with no instances ([ADR 105](doc/adr/0105-itertools-is-an-injected-class-mirroring-the-itertools-module.md)). Each name but `tee` is a class, as in CPython, cloaked under CPython's name: `Itertools.count().class_name()` is `count`. What each answers is a lazy, one-shot iterator that answers `next`, `has_next` and the collection protocol, and prints as `<chain>` without being walked; `count(3)` and `repeat('a', 2)` print as Python's do ([ADR 345](doc/adr/0345-what-python-prints-of-a-callable-or-a-counter-is-printed-in-poop.md)). A tuple it yields is a POOP `tuple`.

| Python | POOP | Answers |
|---|---|---|
| `count(10, 5)`, `cycle(xs)`, `repeat(x, 3)` | `Itertools.count(10, 5)`, `Itertools.cycle(xs)`, `Itertools.repeat(x, 3)` | an iterator; infinite unless `repeat` is given `times` |
| `accumulate(xs, func, initial=…)` | `Itertools.accumulate(xs, lambda a, b: …, initial=…)` | running totals, or the block's running answers |
| `chain(a, b)`, `chain.from_iterable(xss)` | `Itertools.chain(a, b)`, `Itertools.chain.from_iterable(xss)` | the elements of each in turn |
| `islice(xs, stop)`, `islice(xs, start, stop, step)` | the same, on `Itertools` | the elements in that range; a bound may be `none` |
| `takewhile(p, xs)`, `dropwhile(p, xs)`, `filterfalse(p, xs)`, `compress(xs, sel)` | the same, on `Itertools`, with a block for `p` | a filtered iterator; `filterfalse(None, xs)` keeps the falsy elements |
| `groupby(xs, key=f)` | `Itertools.groupby(xs, key=lambda x: …)` | `(key, grouper)` pairs; a `grouper` is CPython's `_grouper` |
| `starmap(f, rows)` | `Itertools.starmap(lambda a, b: …, rows)` | the block's answer for each row |
| `pairwise(xs)`, `batched(xs, n, strict=False)` | the same, on `Itertools` | `tuple`s |
| `product(*xss, repeat=1)`, `permutations(xs, r)`, `combinations(xs, r)`, `combinations_with_replacement(xs, r)` | the same, on `Itertools` | `tuple`s |
| `zip_longest(*xss, fillvalue=None)` | the same, on `Itertools` | `tuple`s, padded with `fillvalue` |
| `tee(xs, n=2)` | `Itertools.tee(xs, n)` | a `tuple` of `n` independent `tee` iterators |

Three collection messages overlap these: `col.filter_false(block)` is `filterfalse`, `col.map(lambda a, b: …)` over pairs is `starmap`, and `col.zip(other)` stops where `zip_longest` pads. Both spellings work.

A wrong kind of argument is refused in POOP's words: `Itertools.cycle(5)` answers `#cycle expects a collection, got an int`. A wrong value raises its mirror, in `itertools`'s sentence where that names no call: `Itertools.combinations(xs, -1)` is `ValueError: r cannot be negative`, and a short strict batch is `ValueError: batched is strict: the last batch is incomplete`. Materialising an infinite iterator never ends, as in Python.

### `Bisect`

Python's `bisect` module, as a class with no instances ([ADR 107](doc/adr/0107-bisect-is-an-injected-class-mirroring-the-bisect-module.md)). Nothing is added to `list` or `tuple`, since Python's have no bisect method.

| Python | POOP | Answers |
|---|---|---|
| `bisect.bisect_left(a, x, lo=0, hi=None, *, key=f)` | `Bisect.bisect_left(a, x, lo=0, hi=None, key=lambda e: …)` | an `int`; `a` is any sorted sequence: a `list`, a `range`, a `deque`, or a class with `__getitem__` ([ADR 321](doc/adr/0321-bisect-searches-any-sequence.md)) |
| `bisect.bisect_right(a, x)`, `bisect.bisect(a, x)` | `Bisect.bisect_right(a, x)`, `Bisect.bisect(a, x)` | an `int`; `bisect` is `bisect_right`, as in Python |
| `bisect.insort_left(a, x)`, `insort_right(a, x)`, `insort(a, x)` | the same, on `Bisect` | `None`; the sequence is changed in place, by its `insert` |

A wrong kind of argument is refused in POOP's words: `Bisect.bisect({1}, 1)` answers `#bisect expects a sequence, got a set`, and `Bisect.insort((1,), 1)` answers `#insort expects a sequence that answers insert, got a tuple`. A wrong value raises `bisect`'s own exception and sentence: `Bisect.bisect([1], 1, -1)` is `ValueError: lo cannot be negative`. Elements that do not order among themselves are refused as `list.sort` refuses them: `Bisect.bisect([1, 2], "a")` is `TypeError: str does not understand #< with an int`.

### `Fnmatch`

Python's `fnmatch` module, as a class with no instances ([ADR 126](doc/adr/0126-fnmatch-is-an-injected-class-mirroring-the-fnmatch-module.md)). Nothing is added to `str`, since Python's has no `fnmatch` method.

| Python | POOP | Answers |
|---|---|---|
| `fnmatch.fnmatch(name, pat)` | `Fnmatch.fnmatch(name, pat)` | a `bool`; case follows the platform, as in Python |
| `fnmatch.fnmatchcase(name, pat)` | `Fnmatch.fnmatchcase(name, pat)` | a `bool`; case always counts |
| `fnmatch.filter(names, pat)`, `fnmatch.filterfalse(names, pat)` | the same, on `Fnmatch` | a `list` of the names that match, or that do not |
| `fnmatch.translate(pat)` | `Fnmatch.translate(pat)` | a `str`, the `re` pattern `Re` takes |

Names and patterns are `str` or `bytes`, as in Python; `translate` takes a `str` only. A wrong kind of argument is refused in POOP's words: `Fnmatch.fnmatch(1, "*")` answers `#fnmatch's name must be a str or a bytes, got an int`, and `Fnmatch.translate(b"*")` answers `#translate's pattern must be a str, got a bytes`. A `str` name against a `bytes` pattern raises `fnmatch`'s own sentence: `TypeError: cannot use a bytes pattern on a string-like object`.

### `Date`, `Time`, `DateTime`, `TimeDelta`, `TimeZone`

Python's `datetime` types, each injected under its own name ([ADR 101](doc/adr/0101-datetime-types-are-injected-under-their-own-names.md)). `DateTime` is a `Date`, as in Python. A subclass's instance moved by a `TimeDelta` or changed by `replace` is of the subclass, as in Python ([ADR 312](doc/adr/0312-a-date-of-a-subclass-stays-of-the-subclass.md)); in a `class Day(Date, Enum)` it is looked up among the members, and a date that is none of them raises `ValueError`.

| Python | POOP | Answers |
|---|---|---|
| `date(y, m, d)`, `time(h, m, s, us, tz, fold=0)`, `datetime(y, m, d, h, …)` | `Date(y, m, d)`, `Time(h, m, s, us, tz, fold=0)`, `DateTime(y, m, d, h, …)` | the value, with Python's parameters and defaults |
| `timedelta(days, seconds, …, weeks)`, `timezone(offset, name)` | `TimeDelta(days, seconds, …, weeks)`, `TimeZone(offset, name)` | a duration; a fixed-offset zone |
| `d.year`, `t.hour`, `td.days`, `dt.tzinfo`, `dt.fold` | the same, read-only attributes | an `int`; a `TimeZone`, a `ZoneInfo` or `None` |
| `date.today()`, `datetime.now(tz)`, `date.fromisoformat(s)`, `datetime.strptime(s, f)`, `datetime.combine(d, t)`, … | `Date.today()`, `DateTime.now(tz)`, `Date.fromisoformat(s)`, `DateTime.strptime(s, f)`, `DateTime.combine(d, t)`, … | every class method, class-side |
| `d.weekday()`, `d.isoformat()`, `d.strftime(f)`, `dt.astimezone(tz)`, `td.total_seconds()`, … | the same | every method but the two below |
| `date.min`, `date.max`, `date.resolution`, `timezone.utc` | `Date.min`, `Date.max`, `Date.resolution`, `TimeZone.utc` | attributes, as in Python |
| `MINYEAR`, `MAXYEAR`, `UTC` | `Date.min.year`, `Date.max.year`, `TimeZone.utc` | |
| `d + td`, `d - d`, `td * 2`, `td / td`, `td // 7`, `td % td`, `d < d` | the same | as in Python; `-td` is `td.negated()`, `abs(td)` is `td.abs()`, `divmod(td, td)` is `td.divmod(td)` |
| `repr(date(2026, 12, 7))` | `Date(2026, 12, 7).repr()` | `Date(2026, 12, 7)`, the POOP expression that builds it |

`timetuple` and `utctimetuple` answer a `Time.struct_time` ([ADR 141](doc/adr/0141-time-carries-the-time-module.md)). `utcnow` and `utcfromtimestamp`, deprecated since Python 3.12, have no POOP form: write `DateTime.now(TimeZone.utc)` and `DateTime.fromtimestamp(ts, TimeZone.utc)`. `tzinfo` is not mirrored, so a zone is a `TimeZone`, a fixed offset, or a `ZoneInfo` (below).

A wrong kind of argument is refused in POOP's words: `Date("2026", 1, 1)` answers `Date's year must be an int, got a str`. A wrong value raises `datetime`'s own exception and sentence: `Date(2026, 13, 1)` is `ValueError: month must be in 1..12, not 13`. An operation Python has not is POOP's binary refusal: `Date(2026, 1, 1) + 1` is `TypeError: Date does not understand #+ with an int`.

### `ZoneInfo`

Python's `zoneinfo.ZoneInfo`, a zone from the tz database with its daylight saving rules, injected under its own name; the module's functions and constant are class-side ([ADR 131](doc/adr/0131-zoneinfo-is-the-zoneinfo-type-and-carries-the-zoneinfo-module.md)). It is a `tzinfo` wherever a `TimeZone` is one: `DateTime(…, tzinfo=z)`, `DateTime.now(z)`, `dt.astimezone(z)`, `dt.replace(tzinfo=z)`.

| Python | POOP | Answers |
|---|---|---|
| `ZoneInfo(key)`, `ZoneInfo.no_cache(key)` | the same | the zone; `ZoneInfo(key)` answers the same zone for the same key |
| `ZoneInfo.from_file(f, /, key=None)` | `ZoneInfo.from_file(Path(p).open("rb"), key=None)` | the zone read from a `File` opened in binary mode |
| `z.key` | the same, a read-only attribute | a `str`, or `None` for a zone read from a file with no key |
| `z.utcoffset(dt)`, `z.dst(dt)`, `z.tzname(dt)`, `z.fromutc(dt)` | the same | as in Python, `dt` a `DateTime` or `None` |
| `ZoneInfo.clear_cache(*, only_keys=None)` | the same | `None` |
| `zoneinfo.available_timezones()` | `ZoneInfo.available_timezones()` | a `set` of `str` |
| `zoneinfo.reset_tzpath(to=None)` | `ZoneInfo.reset_tzpath(to=None)` | `None`; `to` is a `list` or `tuple` of `str` or `Path`, and `ZoneInfo.TZPATH` follows |
| `zoneinfo.TZPATH` | `ZoneInfo.TZPATH` | a `tuple` of `str`, an attribute |
| `zoneinfo.ZoneInfoNotFoundError` | `ZoneInfo.ZoneInfoNotFoundError` | a `KeyError`, as in Python |
| `zoneinfo.InvalidTZPathWarning` | `ZoneInfo.InvalidTZPathWarning` | a `RuntimeWarning`, which `Warnings` filters and records ([ADR 207](doc/adr/0207-what-was-left-out-for-want-of-files-warnings-or-the-machine-is-mirrored.md)) |
| `repr(ZoneInfo("UTC"))` | `ZoneInfo("UTC").repr()` | `ZoneInfo(key='UTC')` |

A key the tz database lacks raises `ZoneInfoNotFoundError: No time zone found with key Nope/Zone`, which `except_(KeyError, …)` catches. A wrong kind is refused in POOP's words: `ZoneInfo(5)` answers `ZoneInfo's key must be a str, got an int`.

### `Secrets`

Python's `secrets` module, as a class with no instances ([ADR 112](doc/adr/0112-secrets-is-an-injected-class-mirroring-the-secrets-module.md)). Every draw comes from the operating system's source, as Python's does; `Random.seed` never touches it.

| Python | POOP | Answers |
|---|---|---|
| `secrets.token_bytes(n)`, `secrets.token_bytes()` | `Secrets.token_bytes(n)`, `Secrets.token_bytes()` | a `bytes` of `n` bytes, `Secrets.DEFAULT_ENTROPY` (32) when `n` is absent |
| `secrets.token_hex(n)`, `secrets.token_urlsafe(n)` | `Secrets.token_hex(n)`, `Secrets.token_urlsafe(n)` | a `str`: `n` random bytes as hex digits, or as URL-safe Base64 |
| `secrets.randbelow(n)`, `secrets.randbits(k)` | `Secrets.randbelow(n)`, `Secrets.randbits(k)` | an `int` in `range(n)`, or of `k` random bits |
| `secrets.choice(seq)` | `Secrets.choice(seq)` | an element of a `list`, `tuple`, `str`, `bytes`, `bytearray` or `range`, as `Random.choice` takes |
| `secrets.compare_digest(a, b)` | `Secrets.compare_digest(a, b)` | a `bool`, compared in constant time; two `str`s of ASCII or two bytes-like values |
| `secrets.DEFAULT_ENTROPY` | `Secrets.DEFAULT_ENTROPY` | an `int` attribute |

A wrong kind of argument is refused in POOP's words: `Secrets.token_hex("16")` answers `#token_hex's nbytes must be an int, got a str`, and `Secrets.compare_digest("a", b"a")` answers `#compare_digest expects two strs or two bytes, got a str and a bytes`. A wrong value is worded by POOP, since CPython's sentence names no message: `Secrets.randbelow(0)` is `ValueError: #randbelow's exclusive_upper_bound must be positive, got 0`. `Secrets.choice([])` keeps `random`'s `IndexError: Cannot choose from an empty sequence`.

`secrets.SystemRandom()` is `random`'s generator class, and is written `Random.SystemRandom()`.

### `Path`

Python's `pathlib.Path`, with the rest of `pathlib` on its class side ([ADR 111](doc/adr/0111-path-is-pathlib-s-path-and-reaches-the-disk-as-python-does.md)).

| Python | POOP | Answers |
|---|---|---|
| `Path("a") / "b"`, `"a" / Path("b")`, `p.joinpath("b", "c")` | the same | a `Path` |
| `p.name`, `p.suffix`, `p.stem`, `p.parent`, `p.anchor`, `p.drive`, `p.root` | the same, read-only attributes | a `str`, or a `Path` for `parent` |
| `p.parts`, `p.parents`, `p.suffixes` | the same | a `tuple` of `str`, a `tuple` of `Path`, a `list` of `str` |
| `Path.cwd()`, `Path.home()`, `Path.from_uri(uri)` | the same | a `Path` |
| `class P(Path): def with_segments(self, *segments): ...` | the same | what builds every path made from the receiver, as in Python; `p.parent`, `p / "b"` and the rest answer the program's class |
| `p.read_text()`, `p.write_text(s)`, `p.read_bytes()`, `p.write_bytes(b)` | the same, with Python's parameters | a `str`, an `int`, a `bytes`, an `int`; text the encoding cannot carry raises `UnicodeDecodeError` or `UnicodeEncodeError`, here as in every file ([ADR 302](doc/adr/0302-text-a-file-cannot-code-is-a-unicodeerror.md)) |
| `with p.open("w") as f: f.write(s)` | `With(lambda: p.open("w")).do(lambda f: f.write(s))` | a `File`: `read`, `readline`, `readlines`, `write`, `writelines`, `seek`, `tell`, `truncate`, `flush`, `fileno`, `close`, the attributes `name` (the path, or the `int` a file was opened by), `mode`, `encoding` and `closed`, and every collection message over its lines |
| `p.iterdir()`, `p.glob("*.py")`, `p.rglob("*.py")`, `p.walk()` | the same | a one-shot iterator; `walk` answers `(dirpath, dirnames, filenames)` tuples, pruned top-down through `dirnames` |
| `p.stat().st_size` | the same | a `stat_result`, whose fields are read-only attributes |
| `p.info` | the same, a read-only attribute | a `PathInfo`, which answers `exists`, `is_dir`, `is_file` and `is_symlink` |
| `p.mkdir(parents=True)`, `p.touch()`, `p.unlink()`, `p.rmdir()`, `p.rename(t)`, `p.copy(t)`, `p.move(t)` | the same | what Python's answer, as POOP values |
| `PurePath`, `PurePosixPath`, `PureWindowsPath` | `Path.PurePath`, `Path.PurePosixPath`, `Path.PureWindowsPath` | a path that never touches the disk |

A failure on the disk raises the mirror of Python's class, `FileNotFoundError`, `FileExistsError`, `PermissionError`, `IsADirectoryError` or `NotADirectoryError`, all under `OSError`. The rest of Python's `OSError` family is mirrored too, for what `Os`, `Subprocess` and the network raise: `BlockingIOError`, `ChildProcessError`, `ConnectionError` with `BrokenPipeError`, `ConnectionAbortedError`, `ConnectionRefusedError` and `ConnectionResetError` under it, `InterruptedError` and `ProcessLookupError`. A caught one answers `errno`, `strerror`, `filename` and `filename2`, as Python's does, so `Try(lambda: Os.kill(pid, 0)).except_(ProcessLookupError, lambda e: (e.errno == Errno.ESRCH).print()).run()` reads the number, and `OSError(2, "gone", "f.txt")` builds a `FileNotFoundError` that prints `[Errno 2] gone: 'f.txt'` ([ADR 237](doc/adr/0237-the-oserror-family-is-mirrored-whole.md)). A wrong kind of argument is refused in POOP's words: `Path(5)` answers `#Path expects a str or a path, got an int`.

### `Glob`

Python's `glob` module, as a class with no instances ([ADR 127](doc/adr/0127-glob-is-an-injected-class-mirroring-the-glob-module.md)). It reads the disk as `Path` does (ADR 111).

| Python | POOP | Answers |
|---|---|---|
| `glob.glob(pathname, *, root_dir=None, recursive=False, include_hidden=False)` | `Glob.glob(pathname, root_dir=…, recursive=True, include_hidden=True)` | a `list` of the matching names, `str` or `bytes` as the pattern is; `root_dir` is a `str`, a `bytes` or a `Path` |
| `glob.iglob(pathname, …)` | `Glob.iglob(pathname, …)` | a one-shot iterator over the same names |
| `glob.escape(pathname)` | `Glob.escape(pathname)` | the name with its pattern characters escaped; `pathname` may be a `Path` |
| `glob.translate(pat, *, recursive=False, include_hidden=False, seps=None)` | `Glob.translate(pat, …)` | a `str`, the `re` pattern `Re` takes |
| `glob.glob(p, dir_fd=fd)`, `iglob` | `Glob.glob(p, dir_fd=fd)`, `iglob` | the names under the directory `fd` is open on, `Os.open(path, Os.O_RDONLY)` ([ADR 355](doc/adr/0355-a-descriptor-goes-where-python-takes-one.md)) |

The pattern is a `str` or a `bytes`, as in Python, and never a `Path`, which Python's `glob` refuses too; `str(p)` is the pattern to write. A wrong kind of argument is refused in POOP's words: `Glob.glob("*", root_dir=1)` answers `#glob's root_dir must be a str, a bytes or a path, got an int`, and `Glob.translate(b"*")` answers `#translate's pattern must be a str, got a bytes`.

### `ElementTree`

Python's `xml.etree.ElementTree`, as a class with no instances ([ADR 144](doc/adr/0144-elementtree-is-an-injected-class-mirroring-xml-etree-elementtree.md)). It reads and writes the disk as `Path` does (ADR 111).

| Python | POOP | Answers |
|---|---|---|
| `ET.fromstring(text)`, `ET.XML(text)`, `ET.fromstringlist(parts)` | `ElementTree.fromstring(text)`, … | an `Element`; `text` is a `str` or a `bytes` |
| `ET.parse(source)`, `ET.ElementTree(root)`, `ET.ElementTree(file=…)` | `ElementTree.parse(source)`, `ElementTree.ElementTree(root)`, … | an `ElementTree`: `getroot`, `find`, `findall`, `findtext`, `iter`, `iterfind`, `parse`, `write`; `source` and `write`'s `file` are a name, a `Path` or an open `File` |
| `ET.Element(tag, attrib, **extra)`, `ET.SubElement(parent, tag, …)`, `ET.Comment(text)`, `ET.PI(target, text)` | `ElementTree.Element(tag, attrib, …)`, … | an `Element` |
| `e.tag`, `e.text`, `e.tail`, `e.attrib` | the same | attributes, assigned as in Python; `e.attrib` is a live `dict` |
| `len(e)`, `e[0]`, `e[0:2]`, `e[0] = c`, `for c in e` | `e.len()`, `e.at(0)`, `e.slice(0, 2)`, `e.at_put(0, c)`, `e.do(…)` | the children, as a collection |
| `e.find(path)`, `e.findall(path)`, `e.findtext(path, default)`, `e.iterfind(path)`, `e.iter(tag)`, `e.itertext()` | the same | an `Element` or `None`, a `list`, a `str`, iterators |
| `e.get(k, default)`, `e.set(k, v)`, `e.keys()`, `e.items()`, `e.append`, `e.extend`, `e.insert`, `e.remove`, `e.clear`, `e.makeelement` | the same | |
| `del e[i]` | `e.pop(i)`, or `e.pop()` for the last | the child taken out |
| `ET.tostring(e, encoding=…)`, `ET.tostringlist(…)`, `ET.indent(tree)`, `ET.dump(e)`, `ET.iselement(x)` | `ElementTree.tostring(e, encoding=…)`, … | a `bytes`, or a `str` with `encoding="unicode"` |
| `ET.iterparse(source, events)` | `ElementTree.iterparse(source, events)` | an iterator of `(event, element)` tuples; `root` once read |
| `ET.XMLPullParser(events)`, `p.feed(data)`, `p.read_events()`, `p.flush()`, `p.close()` | `ElementTree.XMLPullParser(events)`, … | a parser; `read_events` answers a generator of `(event, element)` tuples, the rest `None` ([ADR 370](doc/adr/0370-elementtree-holds-xmlpullparser.md)) |
| `ET.XMLID(text)`, `ET.canonicalize(…)`, `ET.register_namespace(p, uri)` | `ElementTree.XMLID(text)`, … | a `tuple`, a `str`, `None` |
| `except ET.ParseError` | `.except_(ElementTree.ParseError, …)` | the mirror of `ParseError`, an `Exception` (Python's is a `SyntaxError`) |

`e.find` is Python's, which takes a path; the collection message `find`, which takes a block, is not an `Element`'s. A wrong kind of argument is refused in POOP's words: `ElementTree.fromstring(1)` answers `#fromstring's text must be a str or a bytes, got an int`.

### `Counter`, `deque`, `defaultdict`, `OrderedDict`, `namedtuple` and `ChainMap`

Python's `collections` module, as the six names a program imports from it ([ADR 113](doc/adr/0113-collections-is-injected-as-the-names-a-program-imports-from-it.md)). `UserDict`, `UserList` and `UserString` are left out: a program subclasses `dict`, `list` and `str` directly.

| Python | POOP | Answers |
|---|---|---|
| `Counter("abca")`, `Counter(["a", "b"])`, `Counter({"a": 2})`, `Counter(a=2)` | the same | a `Counter`, a `dict` of counts, printed as `Counter({'a': 2, 'b': 1, 'c': 1})`, most common first |
| `c["z"]` | `c.at("z")` | the count, `0` for a key the counter does not hold, which it does not store |
| `c.most_common(n)`, `c.total()`, `c.elements()` | the same | a `list` of `(key, count)` tuples, the sum of the counts, and a `list_iterator` repeating each key by its count |
| `c.update(x)`, `c.subtract(x)` | the same | add or take away the counts of a collection, a mapping or keywords |
| `c + d`, `c - d`, `c \| d`, `c & d`, `c ^ d`, and the in-place forms | the same | a `Counter` of the positive counts; with anything but a `Counter`, a `TypeError`, except that `c \| {...}` answers a `dict`, as in Python |
| `c == d`, `c <= d`, `c < d` | the same | a missing count is zero; against any other mapping, `==` is the dict's |
| `Counter.fromkeys(x)` | none | `NotImplementedError: Counter.fromkeys is undefined — use Counter(collection) instead` |
| `deque(xs, maxlen=n)` | the same | a `deque`, printed as `deque([1, 2], maxlen=3)` |
| `d.append`, `d.appendleft`, `d.pop`, `d.popleft`, `d.extend`, `d.extendleft`, `d.rotate(n)` | the same | as in Python; a pop from an empty deque is `IndexError: deque has no element to remove — it is empty` |
| `d[i]`, `d[i] = x`, `len(d)`, `x in d`, `reversed(d)` | `d.at(i)`, `d.at_put(i, x)`, `d.len()`, `d.includes(x)`, `d.reversed()` | as on `list`; `reversed` answers a `deque` |
| `d.maxlen` | the same | an attribute: the bound, or `None` |
| `d.insert`, `d.remove`, `d.index`, `d.count`, `d.reverse`, `d.clear`, `d.copy`, `d + e`, `d * n`, `<` | the same | as in Python; a deque compares only with a deque |
| `defaultdict(list)`, `defaultdict(lambda: 0, {"a": 1})` | the same | a `dict` that fills a missing key read with `at` by calling the factory, a class or a block; `get` and `includes` never call it. A subclass of any mapping that defines `__missing__` answers `at` for a missing key with it, as in Python |
| `d.default_factory` | the same | an attribute: the factory, or `None` |
| `OrderedDict(pairs)` | the same | a `dict` printed as `OrderedDict({'a': 1})` |
| `od.move_to_end(k, last=False)`, `od.popitem(last=False)` | the same | as in Python; a missing key is `KeyError: OrderedDict has no key 'k'` |
| `od1 == od2` | the same | order-sensitive between two `OrderedDict`s, order-blind against a `dict` |
| `Point = namedtuple("Point", "x y", defaults=[0])` | the same | a new class, a `tuple`; Python's refusals for a bad name are kept |
| `p.x` | the same | an attribute |
| `Point._make(xs)`, `p._replace(x=1)`, `p._asdict()`, `Point._fields`, `Point._field_defaults` | `Point.make(xs)`, `p.replace(x=1)`, `p.asdict()`, `Point.fields`, `Point.field_defaults` | Python's helpers without the underscore, which makes a name unreachable; a field may not take one of their names, nor that of a message a tuple answers (`count`, `index`, …) |
| `ChainMap(m1, m2)` | the same | a mapping reading every mapping in order and writing to the first; a change to any of them shows at once |
| `cm[k]`, `cm[k] = v`, `cm.pop(k)`, `cm.update(...)`, `cm.setdefault(k, v)` | `cm.at(k)`, `cm.at_put(k, v)` and the rest | writes reach the first mapping, which must be a `dict`; a `frozendict` there is a `TypeError` |
| `cm.maps`, `cm.parents`, `cm.new_child(m)` | the same | `maps` and `parents` are attributes; `maps` is the live `list` |

### `Email`

Python's `email` package, as a class with no instances ([ADR 145](doc/adr/0145-email-is-an-injected-class-mirroring-the-email-package.md)). Its submodules are attributes; files go through `Path` and `File`.

| Python | POOP | Answers |
|---|---|---|
| `email.message_from_string(s, policy=…)`, `message_from_bytes`, `message_from_file(fp)`, `message_from_binary_file(fp)` | `Email.message_from_string(s, policy=…)`, … | a `Message` under `compat32`, the default, or an `EmailMessage` under `Email.policy.default`; each takes a message class after its first argument, as in `Email.message_from_string(s, Mail)`, and so do the parsers |
| `EmailMessage()`, `MIMEPart()`, `Message()` | `Email.message.EmailMessage()`, … | a message |
| `msg["To"]`, `msg["To"] = v`, `len(msg)`, `"To" in msg` | `msg.at("To")`, `msg.at_put("To", v)`, `msg.len()`, `msg.includes("To")` | the header's text, or `None` |
| `get`, `get_all`, `keys`, `values`, `items`, `add_header`, `replace_header`, `get_content_type`, `get_param`, `set_param`, `get_filename`, `walk`, `get_payload`, `as_string`, `as_bytes`, … | the same | Python's answers, as POOP values |
| `set_content`, `get_content`, `add_attachment`, `add_alternative`, `add_related`, `get_body`, `iter_attachments`, `iter_parts`, `make_mixed`, … | the same, on an `EmailMessage` or `MIMEPart` | `get_body("plain")` takes one kind as text, as Python's does |
| `msg.policy`, `msg.preamble`, `msg.epilogue`, `msg.defects` | the same | attributes; `defects` is read-only |
| `policy.default`, `SMTP`, `SMTPUTF8`, `HTTP`, `strict`, `compat32` | `Email.policy.default`, … | a policy; its settings (`max_line_length`, `linesep`, `utf8`, …) are read-only attributes, `clone(**changes)` answers a copy. A subclass of `Email.policy.EmailPolicy`, `Policy` or `Compat32` overrides `header_store_parse`, `header_fetch_parse`, `header_source_parse`, `header_max_count`, `fold`, `fold_binary`, `handle_defect` and `register_defect` |
| `email.parser.Parser(policy=…)`, `BytesParser`, `HeaderParser`, `BytesHeaderParser` | `Email.parser.Parser(policy=…)`, … | `parse(fp)`, `parsestr(text)`, `parsebytes(data)` |
| `email.utils.formataddr`, `parseaddr`, `getaddresses`, `formatdate`, `format_datetime`, `parsedate_to_datetime`, `make_msgid`, `localtime`, … | `Email.utils.formataddr`, … | a `str`, a `tuple`, a `list`, a `DateTime` |
| `except email.errors.MessageError` | `.except_(Email.errors.MessageError, …)` | the mirrors of `email.errors`' exceptions; every defect a `strict` policy raises is `Email.errors.MessageDefect` |

A header object is answered as its text: `msg.at("To").addresses` has no POOP form; `Email.utils.getaddresses([msg.at("To")])` answers the pairs. `Charset`, `Header`, the generators, the `FeedParser`s and `email.mime` are not mirrored.

A policy's `header_factory` and `message_factory`, and a `content_manager` given to `clone` or to `get_content` and `set_content`, are called with POOP values, as a Python program's are with Python's ([ADR 243](doc/adr/0243-email-calls-back-with-poop-values.md)).

### `Zlib`

Python's `zlib` module, as a class with no instances ([ADR 120](doc/adr/0120-zlib-is-an-injected-class-mirroring-the-zlib-module.md)). Nothing is added to `bytes`, since Python's has no compression method.

| Python | POOP | Answers |
|---|---|---|
| `zlib.MAX_WBITS`, `zlib.Z_BEST_COMPRESSION`, `zlib.ZLIB_VERSION`, … | `Zlib.MAX_WBITS`, `Zlib.Z_BEST_COMPRESSION`, `Zlib.ZLIB_VERSION`, … | attributes: an `int`, or a `str` for the two versions |
| `zlib.compress(data, /, level=-1, wbits=15)` | `Zlib.compress(data, level, wbits)` | `bytes`; `data` is a buffer |
| `zlib.decompress(data, /, wbits=15, bufsize=16384)` | `Zlib.decompress(data, wbits, bufsize)` | `bytes` |
| `zlib.crc32(data, value=0, /)`, `zlib.adler32(data, value=1, /)` | `Zlib.crc32(data, value)`, `Zlib.adler32(data, value)` | an `int` |
| `zlib.crc32_combine(c1, c2, len2)`, `zlib.adler32_combine(a1, a2, len2)` | the same, on `Zlib` | an `int` |
| `zlib.compressobj(level, method, wbits, memLevel, strategy, zdict)` | the same, on `Zlib` | a `Compress`: `compress(data)`, `flush(mode)`, `copy()` |
| `zlib.decompressobj(wbits, zdict)` | the same, on `Zlib` | a `Decompress`: `decompress(data, max_length)`, `flush(length)`, `copy()`, and the attributes `eof`, `unused_data` and `unconsumed_tail` |
| `except zlib.error` | `except_(Zlib.error, …)` | the class of every failure `zlib` reports, under `Exception` |

A wrong kind of argument is refused in POOP's words: `Zlib.compress("text")` answers `#compress expects bytes, got a str`. A stream `zlib` cannot read raises `Zlib.error` with `zlib`'s own sentence: `Zlib.decompress(b"xx")` is `error: Error -3 while decompressing data: incorrect header check`.


### `Csv`

Python's `csv` module, as a class with no instances ([ADR 115](doc/adr/0115-csv-is-an-injected-class-mirroring-the-csv-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `csv.QUOTE_ALL`, `csv.QUOTE_NONNUMERIC`, … | `Csv.QUOTE_ALL`, `Csv.QUOTE_NONNUMERIC`, … | an `int` attribute |
| `csv.reader(f, delimiter=";")` | `Csv.reader(f, delimiter=";")` | a `reader`: an iterator of `list`s of `str`; `f` is any collection of `str` lines; `r.line_num` and `r.dialect` are read-only attributes |
| `w = csv.writer(f)`, `w.writerow(row)`, `w.writerows(rows)` | `w = Csv.writer(f)`, `w.writerow(row)`, `w.writerows(rows)` | a `writer`; `f` is anything that answers `write`, which receives each line as a `str`; `writerow` answers what `write` answered |
| `csv.DictReader(f, fieldnames=None, restkey=None, restval=None)` | `Csv.DictReader(f, fieldnames=None, restkey=None, restval=None)` | an iterator of `dict`s; `fieldnames`, `restkey`, `restval` are attributes, `line_num` read-only |
| `csv.DictWriter(f, ["a", "b"], restval="", extrasaction="raise")` | `Csv.DictWriter(f, ["a", "b"], restval="", extrasaction="raise")` | `writeheader`, `writerow(dict)`, `writerows`; `fieldnames`, `restval`, `extrasaction` are attributes |
| `class D(csv.excel): delimiter = ";"` | the same, or `Csv.excel(delimiter=";")` | a dialect; `excel`, `excel_tab` and `unix_dialect` carry Python's defaults, `Csv.Dialect(...)` takes every setting; the eight settings are read-only attributes, `d.delimiter` |
| `csv.register_dialect("pipes", delimiter="\|")`, `get_dialect`, `unregister_dialect`, `list_dialects()` | `Csv.register_dialect("pipes", delimiter="\|")`, … | `None`, a `Dialect`, `None`, a `list` of `str`s |
| `csv.field_size_limit()`, `csv.field_size_limit(10)` | `Csv.field_size_limit()`, `Csv.field_size_limit(10)` | the old limit, an `int` |
| `csv.Sniffer().sniff(sample)`, `.has_header(sample)` | `Csv.Sniffer().sniff(sample)`, `.has_header(sample)` | a `Dialect`, a `bool`; `preferred` is an attribute |
| `except csv.Error` | `.except_(Csv.Error, …)` | the mirror of `csv.Error` |

A wrong kind of argument is refused in POOP's words: `Csv.reader(5)` answers `#reader reads a collection of str lines, got an int`, a `bytes` line answers `#reader reads lines of str, got a bytes — open the file in text mode`, and `Csv.reader(lines, delimit=",")` answers `#reader has no setting named delimit`. A wrong value raises `csv`'s own sentence, as `Csv.Error` where `csv` raises `csv.Error`: `unexpected end of data`, `unknown dialect`.

### `dataclass`, `field`, `KW_ONLY`, `InitVar` and `Dataclasses`

Python's `dataclasses` module ([ADR 125](doc/adr/0125-dataclass-is-the-one-decorator-a-class-takes.md)). The names a class body uses are injected; the module's functions are messages of `Dataclasses`, a class with no instances.

| Python | POOP | Answers |
|---|---|---|
| `@dataclass`, `@dataclass(frozen=True, order=True, …)` | the same, over a class | the class, with `__init__`, `repr`, `==`, the orderings and `hash` as Python generates them |
| `field(default=…, default_factory=…, repr=False, …)`, `x: KW_ONLY`, `y: InitVar` | the same, in the class body | |
| `p.x`, `p.x = 1` | the same | a field is an attribute |
| `dataclasses.replace(p, x=1)`, `copy.replace(p, x=1)` | `Dataclasses.replace(p, x=1)`, `p.replace(x=1)` | a new instance |
| `fields(p)`, `asdict(p)`, `astuple(p)`, `is_dataclass(p)` | `Dataclasses.fields(p)`, `Dataclasses.asdict(p)`, … | a `tuple` of `Field`s, whose `metadata` is a read-only mapping, a `dict`, a `tuple`, a `bool` |
| `make_dataclass("P", ["x", ("y", int)])` | `Dataclasses.make_dataclass("P", ["x", ("y", int)])` | a class built on `Object`; `namespace` is a `dict` of its methods |
| `FrozenInstanceError`, `MISSING`, `Field` | `Dataclasses.FrozenInstanceError`, `Dataclasses.MISSING`, `Dataclasses.Field` | `f.repr` and `f.hash` are a `Field`'s attributes, as in Python, so its text is `str(f)` |

A field may have any name, `name` and `hash` included, though every class answers a message of that name ([ADR 333](doc/adr/0333-a-field-or-an-argument-is-the-program-s-under-any-name.md)). A generated comparison answers a POOP `bool`, and a dataclass prints as its `repr` unless the class defines `__str__`, as in Python. Assigning to a field of a frozen instance raises `Dataclasses.FrozenInstanceError`, an `AttributeError`, with `dataclasses`' sentence: `cannot assign to field 'x'`. `InitVar[int]` is refused by `no_subscript`; write `InitVar` bare, as Python also accepts.

### `SimpleNamespace`

Python's `types.SimpleNamespace` ([ADR 369](doc/adr/0369-simplenamespace-is-injected-under-its-own-name.md)). A program may extend it.

| Python | POOP | Answers |
|---|---|---|
| `SimpleNamespace(x=1)`, `SimpleNamespace({"x": 1}, y=2)`, `SimpleNamespace([("x", 1)])` | the same | a `SimpleNamespace` |
| `n.x`, `n.x = 2`, `del n.x` | the same | the value held |
| `n == m` | the same | whether both hold equal values under the same names |
| `copy.replace(n, x=2)` | `Copy.replace(n, x=2)` | another, with the changes |
| `vars(n)` | `n.get_attr(name)`, `n.has_attr(name)` | one attribute at a time; `vars` is banned |

An attribute may take the name of a message, `name` or `format`, and is then what `n.name` answers. A `SimpleNamespace` has no hash. `Copy`, `Pickle` and `Pprint` take one as Python's modules do.

### `Argparse`

Python's `argparse` module, as a class with no instances ([ADR 143](doc/adr/0143-argparse-is-an-injected-class-mirroring-the-argparse-module.md)).

| Python | POOP | Notes |
|---|---|---|
| `argparse.ArgumentParser(prog, usage, description, epilog, parents, formatter_class, …, exit_on_error, *, suggest_on_error, color)` | `Argparse.ArgumentParser(…)` | `prog` defaults to the program's file name; `parents` is a list of parsers; `formatter_class` is one of the five on `Argparse` |
| `p.add_argument(*names, action=, nargs=, const=, default=, type=, choices=, required=, help=, metavar=, dest=, version=, deprecated=)` | the same | answers an `Action` whose settings are assignable attributes; `type` is a block or a class called with the `str`; `action` is a name, `Argparse.BooleanOptionalAction` or a subclass of `Argparse.Action` |
| `p.parse_args(args=None, namespace=None)` | the same | a `Namespace`; with no `args`, the words after the program's file |
| `p.parse_known_args`, `parse_intermixed_args`, `parse_known_intermixed_args` | the same | the known ones answer a `(namespace, rest)` tuple |
| `p.add_argument_group`, `add_mutually_exclusive_group`, `add_subparsers` → `add_parser` | the same | `ArgumentGroup`, `MutuallyExclusiveGroup`, `SubParsersAction`; `add_subparsers` takes a `parser_class`; `required` is assigned on the last two, and a group takes an `argument_default` and a `conflict_handler` of its own |
| `p.set_defaults(**kw)`, `p.get_default(dest)` | the same | |
| `p.format_usage()`, `format_help()`, `print_usage(file)`, `print_help(file)` | the same | `file` is a `File`, or standard output |
| `p.error(message)` | the same | prints the usage and ends the program with status 2 |
| `args.name`, `"name" in args` | `args.name`, `args.includes("name")` | an attribute, assignable, under any name, and a list it holds is changed in place, as by `args.files.append("c")` ([ADR 338](doc/adr/0338-a-list-an-object-keeps-is-the-one-it-answers.md)): `args.format` is the value of `--format` ([ADR 333](doc/adr/0333-a-field-or-an-argument-is-the-program-s-under-any-name.md)); a `bool`; `Argparse.Namespace(**kw)` builds one |
| `argparse.ArgumentError`, `ArgumentTypeError` | `Argparse.ArgumentError`, `Argparse.ArgumentTypeError` | under `Exception`; a `type` raises the second to word its refusal |
| `argparse.SUPPRESS`, `OPTIONAL`, `ZERO_OR_MORE`, `ONE_OR_MORE`, `PARSER`, `REMAINDER` | the same on `Argparse` | attributes |
| `p.exit(status=0, message=None)`, `p.convert_arg_line_to_args(line)` | the same | prints the message and ends the program with the status; a `list` of `str`s |
| `class P(argparse.ArgumentParser)` | `class P(Argparse.ArgumentParser)` | a parser that writes its own `error`, `exit`, `format_help`, `format_usage`, `print_help`, `print_usage`, `parse_known_args`, `parse_known_intermixed_args` or `convert_arg_line_to_args` uses it wherever Python's would, and so do its subcommands ([ADR 317](doc/adr/0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md)) |
| `class A(argparse.Action)` | `class A(Argparse.Action)` | its `__call__(self, parser, namespace, values, option_string=None)` runs when the argument is met; `setattr(namespace, self.dest, v)` is `namespace.set_attr(self.dest, v)` ([ADR 323](doc/adr/0323-a-program-s-action-is-the-one-argparse-runs.md)) |
| `p.register` | none | pass the action's class as `action=` |
| `argparse.FileType` | none | deprecated; take a `Path` as the `type` and open it |

A usage error or `--help` ends the program as it ends a Python one: `argparse` prints the message, and the program stops with status 2 or 0, past any `Try` but one that catches `SystemExit`, as in Python. With `exit_on_error=False` a parse error is raised as `Argparse.ArgumentError` instead. A wrong kind of argument is refused in POOP's words: `add_argument("x", type=5)` answers `#add_argument's type must be a block or a class, got an int`.

### `Logging`

Python's `logging` module, as a class with no instances ([ADR 142](doc/adr/0142-logging-is-an-injected-class-mirroring-the-logging-module.md)).

| Python | POOP | Notes |
|---|---|---|
| `logging.getLogger(name)` | `Logging.getLogger(name)` | the same `Logger` for the same name; `Logging.root` is the root |
| `logging.basicConfig(**kw)` | `Logging.basicConfig(**kw)` | `filename` takes a `str` or a `Path`, `stream` a `File`, `handlers` a list of handlers |
| `logging.debug(…)` … `logging.critical(…)`, `fatal`, `exception`, `log` | the same on `Logging` | through the root logger |
| `logging.DEBUG` … `logging.CRITICAL`, `NOTSET`, `WARN`, `FATAL`, `BASIC_FORMAT` | the same on `Logging` | attributes |
| `logging.disable`, `getLevelName`, `getLevelNamesMapping`, `addLevelName`, `makeLogRecord`, `getHandlerByName`, `getHandlerNames`, `shutdown` | the same on `Logging` | |
| `logger.info(msg, *args, exc_info=…, stack_info=…, stacklevel=…, extra=…)` and the other levels | the same | `exc_info` is a flag or a caught `Error`; the record names the program's line, and a block's frame is `<block>` |
| `logger.setLevel`, `getEffectiveLevel`, `isEnabledFor`, `addHandler`, `removeHandler`, `hasHandlers`, `addFilter`, `removeFilter`, `getChild`, `getChildren`, `handle`, `filter` | the same | a filter is a `Logging.Filter` or a block |
| `logger.name`, `level`, `parent`, `handlers`, `filters`, `root` | the same | read-only attributes; `handlers` and `filters` are the lists the logger keeps, so `logger.handlers.clear()` takes its handlers out ([ADR 338](doc/adr/0338-a-list-an-object-keeps-is-the-one-it-answers.md)) |
| `logger.propagate`, `logger.disabled` | the same | assignable, as in Python |
| `logging.Handler`, `StreamHandler(stream)`, `FileHandler(filename, mode, encoding, delay, errors)`, `NullHandler` | `Logging.Handler`, … | `stream` is a `File` or absent for standard error, and is answered as `handler.stream`; a subclass defines `emit`, and its own `handle`, `filter`, `format`, `flush`, `close`, `handleError`, `createLock`, `acquire` or `release` is the one used ([ADR 317](doc/adr/0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md)) |
| `handler.setLevel`, `setFormatter`, `format`, `emit`, `handle`, `filter`, `flush`, `close`, `get_name`, `set_name` | the same | `name` and `terminator` are assignable attributes, and `terminator` can be written in a class body; `level` and `formatter` are read-only |
| `class L(logging.Logger)` | `class L(Logging.Logger)` | its own `isEnabledFor`, `getEffectiveLevel`, `handle`, `callHandlers`, `findCaller`, `makeRecord` and the rest are the ones used |
| `logging.Formatter(fmt, datefmt, style, validate, *, defaults)` | `Logging.Formatter(…)` | `format`, `formatTime`, `formatMessage`, `formatException`, `formatStack`, `usesTime`, each used where a subclass writes it; `formatException` is handed the caught exception, as `record.exc_info` answers it; `datefmt`, `default_time_format`, `default_msec_format` and `converter` are assignable, on an object or in a class body ([ADR 339](doc/adr/0339-a-class-body-and-a-record-hold-what-python-lets-them-hold.md)); a `{`-style field that reads an attribute or an item (`{msg.__class__}`) is refused, as in `Str.format` (ADR 212) |
| `logging.Filter(name)` | `Logging.Filter(name)` | `filter(record)` answers a `bool`; `name` and `nlen` are attributes |
| `logging.LogRecord(…)` | `Logging.LogRecord(…)` | `getMessage()`; every field is an attribute, an `extra` key reads as one, and a filter can add another, `record.ip = "10.0.0.1"`, for a format to read ([ADR 339](doc/adr/0339-a-class-body-and-a-record-hold-what-python-lets-them-hold.md)) |
| `logging.LoggerAdapter(logger, extra=None, merge_extra=False)` | `Logging.LoggerAdapter(…)` | a logger's messages, each through `process(msg, kwargs)`, which a subclass overrides and answers the pair of; `kwargs` is a `dict`, changed with `at_put`; `logger`, `extra` and `merge_extra` are attributes ([ADR 322](doc/adr/0322-logging-answers-loggeradapter.md)) |
| `logging.handlers.RotatingFileHandler(filename, mode, maxBytes, backupCount, …)`, `TimedRotatingFileHandler(filename, when, interval, backupCount, …)`, `WatchedFileHandler`, `BaseRotatingHandler` | `Logging.handlers.RotatingFileHandler(…)`, … | `namer` and `rotator` take a block, or are methods of a subclass; its own `shouldRollover`, `doRollover`, `computeRollover`, `getFilesToDelete`, `rotation_filename` or `rotate` is the one used ([ADR 359](doc/adr/0359-logging-holds-handlers.md)) |
| `logging.handlers.QueueHandler(queue)`, `QueueListener(queue, *handlers, respect_handler_level=False)` | the same on `Logging.handlers` | the queue is a `Queue.Queue`, a `Multiprocessing.Queue` or any object that answers `put_nowait` and `get`; `With(lambda: listener)` starts and stops it |
| `logging.handlers.MemoryHandler(capacity, flushLevel, target, flushOnClose)`, `BufferingHandler(capacity)` | the same on `Logging.handlers` | `buffer` is the list of the `LogRecord`s held |
| `logging.handlers.SocketHandler`, `DatagramHandler`, `SysLogHandler`, `SMTPHandler`, `HTTPHandler`, and `DEFAULT_TCP_LOGGING_PORT` and the other ports | the same on `Logging.handlers` | a record goes down a socket as Python pickles it, so either language reads the other's |
| `logging.config.dictConfig(config)` | `Logging.config.dictConfig(config)` | a class is named by a text, `"logging.StreamHandler"`, `"Logging.StreamHandler"` or `"__main__.Shout"`, looked up in what the program has in scope and never imported, or is given itself ([ADR 360](doc/adr/0360-logging-config-finds-what-a-text-names-in-the-program.md)) |
| `logging.config.fileConfig(fname, defaults, disable_existing_loggers, encoding)` | `Logging.config.fileConfig(…)` | `args`, `kwargs` and `defaults` in the file hold literals and names in scope, and are not run as code |
| `logging.config.listen`, `stopListening`, `DictConfigurator`; `logging.handlers.NTEventLogHandler` | none | they apply what anyone sends to a port, are `dictConfig`'s own machinery, or write to the log of Windows |
| `BufferingFormatter` | none | left for a later change |
| `setLoggerClass`, `getLoggerClass`, `setLogRecordFactory`, `getLogRecordFactory`, `raiseExceptions`, `lastResort`, `captureWarnings`, `warn` | none | they replace `logging`'s own machinery, capture a module POOP does not have, or are deprecated |

A logged exception prints the program's own frames and the failure in POOP's words, as an uncaught one is reported. A wrong kind of argument is refused in POOP's words: `log.setLevel([1])` answers `#setLevel's level must be an int or a level name, got a list`; a wrong value in `logging`'s: `log.setLevel("LOUD")` answers `ValueError: Unknown level: 'LOUD'`.

### `Base64`

Python's `base64` module, as a class with no instances ([ADR 110](doc/adr/0110-base64-is-an-injected-class-mirroring-the-base64-module.md)). Nothing is added to `bytes`, since Python's has no Base64 method.

| Python | POOP | Answers |
|---|---|---|
| `base64.b64encode(s, altchars=None, *, padded=True, wrapcol=0)` | the same, on `Base64` | a `bytes`; `s` is a buffer |
| `base64.b64decode(s, altchars=None, validate=…, *, padded=True, ignorechars=…, canonical=False)` | the same, on `Base64` | a `bytes`; `s` may also be an ASCII `str` |
| `standard_b64*`, `urlsafe_b64*`, `b32*`, `b32hex*`, `b16*`, `b85*`, `a85*`, `z85*`, `encodebytes`, `decodebytes` | the same, on `Base64` | a `bytes`; every parameter as in Python |
| `base64.MAXLINESIZE`, `base64.MAXBINSIZE` | `Base64.MAXLINESIZE`, `Base64.MAXBINSIZE` | an `int` attribute |
| `base64.encode(input, output)`, `base64.decode(input, output)` | the same, on `Base64` | `None`; each reads a `File` opened as bytes and writes another ([ADR 207](doc/adr/0207-what-was-left-out-for-want-of-files-warnings-or-the-machine-is-mirrored.md)) |
| `except binascii.Error` | `except_(ValueError, …)` | a malformed encoding; `base64` exports no name for it |

A wrong kind of argument is refused in POOP's words: `Base64.b64encode("hi")` answers `#b64encode's s must be a bytes-like object, got a str`, and a flag such as `padded` must be a `bool` or an `int`. A wrong value raises `base64`'s sentence: `Base64.b64decode("abc")` is `Error: Incorrect padding`.

### `Hashlib`

Python's `hashlib` module, as a class with no instances ([ADR 109](doc/adr/0109-hashlib-is-an-injected-class-mirroring-the-hashlib-module.md)). What it answers are POOP types named and behaving as Python's hash objects. Nothing is added to `bytes`, since Python's has no digest method.

| Python | POOP | Answers |
|---|---|---|
| `hashlib.sha256(data=b"", *, usedforsecurity=True)`, and `md5`, `sha1`, `sha224`, `sha384`, `sha512`, `sha3_*` | the same, on `Hashlib` | a `HASH`; `data` is a buffer |
| `hashlib.shake_128(data)`, `hashlib.shake_256(data)` | the same, on `Hashlib` | a `HASHXOF`, whose `digest(length)` and `hexdigest(length)` take the length |
| `hashlib.blake2b(data, *, digest_size, key, salt, person, …)`, `blake2s` | the same, on `Hashlib` | a `blake2b` or `blake2s`; `Hashlib.blake2b.SALT_SIZE` and the other size constants are attributes |
| `hashlib.new(name, data=b"", **kwargs)` | `Hashlib.new(name, data)` | the hash object of that algorithm; keywords only for BLAKE2 |
| `h.update(data)`, `h.digest()`, `h.hexdigest()`, `h.copy()` | the same | `None`; a `bytes`; a `str`; a new hash object |
| `h.name`, `h.digest_size`, `h.block_size` | the same | a read-only attribute, as in Python |
| `hashlib.pbkdf2_hmac(hash_name, password, salt, iterations, dklen=None)`, `hashlib.scrypt(password, *, salt, n, r, p, maxmem=0, dklen=64)` | the same, on `Hashlib` | a `bytes` |
| `hashlib.file_digest(f, "sha256")`, `hashlib.file_digest(f, hashlib.sha256)` | `Hashlib.file_digest(f, "sha256")`, `Hashlib.file_digest(f, Hashlib.sha256)` | the hash object; `f` a `File` opened as bytes, the digest a name, one of `Hashlib`'s constructors, or a block that answers a hash or an `HMAC` to feed ([ADR 207](doc/adr/0207-what-was-left-out-for-want-of-files-warnings-or-the-machine-is-mirrored.md)) |
| `hashlib.algorithms_guaranteed`, `hashlib.algorithms_available` | `Hashlib.algorithms_guaranteed`, `Hashlib.algorithms_available` | a `frozenset` of `str`, where Python has a `set` |

A wrong kind of argument is refused in POOP's words: `Hashlib.sha256("poop")` answers `#sha256's data must be a bytes-like object, got a str`. A wrong value raises `hashlib`'s sentence: `Hashlib.new("nope")` is `ValueError: unsupported hash algorithm nope`.

The constructors' `string` keyword, a deprecated alias of `data`, has no POOP form.

### `Hmac`

Python's `hmac` module, as a class with no instances ([ADR 177](doc/adr/0177-hmac-is-an-injected-class-mirroring-the-hmac-module.md)). What it answers is an `HMAC`, a POOP type named and behaving as Python's.

| Python | POOP | Answers |
|---|---|---|
| `hmac.new(key, msg=None, digestmod)`, `hmac.HMAC(key, msg=None, digestmod)` | the same, on `Hmac` | an `HMAC`; `key` is a `bytes` or `bytearray`, `msg` a bytes-like object |
| `digestmod="sha256"`, `digestmod=hashlib.sha256` | `"sha256"`, `Hashlib.sha256`, `Hashlib.blake2b` | the digest, by name or by `Hashlib`'s constructor |
| `h.update(msg)`, `h.digest()`, `h.hexdigest()`, `h.copy()` | the same | `None`; a `bytes`; a `str`; a new `HMAC` |
| `h.name`, `h.digest_size`, `h.block_size` | the same | a read-only attribute, as in Python |
| `hmac.digest(key, msg, digest)` | the same, on `Hmac` | a `bytes` |
| `hmac.compare_digest(a, b)` | the same, on `Hmac` | a `bool`; two ASCII `str`s or two bytes-like objects |
| `hmac.trans_36`, `hmac.trans_5C`, `hmac.digest_size` | the same, on `Hmac` | a `bytes`; `None` |

A wrong kind of argument is refused in POOP's words: `Hmac.new("key", b"msg", "sha256")` answers `#new's key must be a bytes or a bytearray, got a str`, and a missing digest `#new's digestmod is required`. A wrong value raises `hmac`'s sentence: `Hmac.new(b"key", b"msg", "nope")` is `ValueError: unsupported hash algorithm nope`.

A block of the program's own, or a module, is not a digest: `digestmod` takes a name or one of `Hashlib`'s constructors.

### `Uuid`

Python's `uuid` module, as a class with no instances ([ADR 108](doc/adr/0108-uuid-is-an-injected-class-mirroring-the-uuid-module.md)). What it answers is a POOP `UUID` with the fields of Python's `uuid.UUID`.

| Python | POOP | Answers |
|---|---|---|
| `uuid.uuid4()`, `uuid.uuid7()`, `uuid.uuid8(a, b, c)` | the same, on `Uuid` | a `UUID` |
| `uuid.uuid1(node=None, clock_seq=None)`, `uuid.uuid6(node=None, clock_seq=None)`, `uuid.getnode()` | the same, on `Uuid` | a `UUID`; an `int`, the host's hardware address ([ADR 207](doc/adr/0207-what-was-left-out-for-want-of-files-warnings-or-the-machine-is-mirrored.md)) |
| `uuid.SafeUUID`, `u.is_safe` | `Uuid.SafeUUID`, `u.is_safe` | an enum of `safe`, `unsafe` and `unknown`; one of its members |
| `uuid.uuid3(namespace, name)`, `uuid.uuid5(namespace, name)` | the same, on `Uuid` | a `UUID`; `name` is a `str` or a `bytes` |
| `uuid.NAMESPACE_DNS`, `NAMESPACE_URL`, `NAMESPACE_OID`, `NAMESPACE_X500`, `NIL`, `MAX` | the same, on `Uuid` | a `UUID` attribute |
| `uuid.RFC_4122`, `RESERVED_NCS`, `RESERVED_MICROSOFT`, `RESERVED_FUTURE` | the same, on `Uuid` | a `str` attribute |
| `uuid.UUID(hex)`, `UUID(bytes=…)`, `UUID(bytes_le=…)`, `UUID(fields=…)`, `UUID(int=…, version=…)` | `Uuid.UUID(…)`, the same keywords | a `UUID` |
| `u.hex`, `u.int`, `u.bytes`, `u.urn`, `u.version`, `u.variant`, `u.fields`, `u.node`, `u.time`, … | the same | a read-only attribute, as in Python; `u.version` is `None` for `NIL` and `MAX` |
| `str(u)`, `int(u)`, `u == v`, `u < v`, `{u: …}` | the same | as in Python: the canonical text, the 128-bit value, comparison and hashing by value |

A wrong kind of argument is refused in POOP's words: `Uuid.uuid5("ns", "x")` answers `#uuid5's namespace must be a UUID, got a str`. A wrong value raises `uuid`'s sentence: `Uuid.UUID("nope")` is `ValueError: badly formed hexadecimal UUID string`.

### `Gzip`

Python's `gzip` module, as a class with no instances ([ADR 121](doc/adr/0121-gzip-is-an-injected-class-mirroring-the-gzip-module.md)). Nothing is added to `bytes` or `File`, since Python's have no gzip method.

| Python | POOP | Answers |
|---|---|---|
| `gzip.compress(data, compresslevel=6, *, mtime=0)` | `Gzip.compress(data, compresslevel, mtime=0)` | `bytes`; `data` is a buffer |
| `gzip.decompress(data)` | `Gzip.decompress(data)` | `bytes` |
| `gzip.open(filename, mode="rb", compresslevel=6, encoding, errors, newline)` | `Gzip.open(filename, mode, compresslevel, encoding, errors, newline)` | a `File`: `bytes` in binary mode, `str` in text mode (`"rt"`, `"wt"`); `filename` is a `str`, a `Path` or an open binary `File` |
| `except gzip.BadGzipFile` | `except_(Gzip.BadGzipFile, …)` | the class of a stream that is not gzip, under `OSError` |

`gzip.GzipFile` has no POOP form: `Gzip.open` answers its instances as a `File`. A wrong kind of argument is refused in POOP's words: `Gzip.compress("text")` answers `#compress expects bytes, got a str`. A failure raises `gzip`'s own exception and sentence: `Gzip.decompress(b"hello")` is `BadGzipFile: Not a gzipped file (b'he')`, a stream cut short is `EOFError`, and a corrupt deflate stream is `Zlib.error`.


### `Tomllib`

Python's `tomllib` module, as a class with no instances ([ADR 122](doc/adr/0122-tomllib-is-an-injected-class-mirroring-the-tomllib-module.md)). Nothing is added to `str` or `File`, since Python's have no TOML method.

| Python | POOP | Answers |
|---|---|---|
| `tomllib.loads(s, /, *, parse_float=float)` | `Tomllib.loads(s, parse_float=lambda text: …)` | a `dict`; `s` is a `str` |
| `tomllib.load(fp, /, *, parse_float=float)` | `Tomllib.load(f, parse_float=lambda text: …)` | a `dict`; `f` is a `File` opened with `"rb"` |
| `except tomllib.TOMLDecodeError` | `except_(Tomllib.TOMLDecodeError, …)` | the class of a document that is not TOML, under `ValueError` |

A TOML table answers as a `dict`, an array as a `list`, a string as a `str`, an integer as an `int`, a float as a `float` (or what `parse_float` answers for its text), a boolean as a `bool`, and a date, a time or a date-time as a `Date`, a `Time` or a `DateTime`. A wrong kind of argument is refused in POOP's words: `Tomllib.load(Path("a.toml").open())` answers `#load expects a file opened as bytes, as in Path("config.toml").open("rb"), got a text file`. A document that is not TOML raises `tomllib`'s own sentence: `Tomllib.loads("a b")` is `TOMLDecodeError: Expected '=' after a key in a key/value pair (at line 1, column 3)`.


### `Operator`

Python's `operator` module, as a class with no instances ([ADR 123](doc/adr/0123-operator-is-an-injected-class-mirroring-the-operator-module.md)). Nothing is added to the types, since Python's have no method that takes both operands.

| Python | POOP | Answers |
|---|---|---|
| `operator.add(a, b)`, `sub`, `mul`, `lt`, `eq`, … | `Operator.add(a, b)`, … | what `a + b`, `a < b`, … answer |
| `operator.iadd(a, b)`, `isub`, … | `Operator.iadd(a, b)`, … | what `a += b` leaves in `a`; a `list` is extended in place |
| `operator.neg(a)`, `pos(a)`, `invert(a)`, `abs(a)`, `not_(a)` | `Operator.neg(a)`, … | `a.negated()`, `a.positive()`, `a.bit_invert()`, `a.abs()`, `a.not_()` |
| `operator.getitem(a, k)`, `setitem(a, k, v)`, `delitem(a, k)` | `Operator.getitem(a, k)`, … | `a.at(k)`; `a.at_put(k, v)` and `a.pop(k)`, answering `None` |
| `operator.contains(a, b)`, `is_(a, b)`, `is_none(a)` | `Operator.contains(a, b)`, … | `a.includes(b)`, `a.is_identical(b)`, `a.is_none()` |
| `operator.itemgetter(1)`, `attrgetter("x")`, `methodcaller("m", 1)` | the same, on `Operator` | a callable that sends `at`, `get_attr` or the message, usable as `key=`, and prints as Python's, `operator.itemgetter(1)` |

A wrong kind of argument is refused in POOP's words: `Operator.concat(1, 2)` answers `#concat expects a sequence, got an int`. A receiver that lacks the replacing message is refused as any send is: `Operator.neg([1])` answers `list does not understand #negated`. The dunder aliases (`operator.__add__`) are not mirrored.

### `Functools`

Python's `functools` module, as a class with no instances ([ADR 124](doc/adr/0124-functools-is-an-injected-class-mirroring-the-functools-module.md)). The collections keep `xs.reduce(start, block)`.

| Python | POOP | Answers |
|---|---|---|
| `functools.reduce(f, xs, initial)` | `Functools.reduce(block, xs, initial)` | the fold; `initial` may be left out |
| `functools.partial(f, 1, k=2)`, `functools.Placeholder` | `Functools.partial(block, 1, k=2)`, `Functools.Placeholder` | a `partial`, with `func`, `args` and `keywords` as attributes, which prints as Python's, `functools.partial(<class 'int'>, base=2)` |
| `functools.cmp_to_key(cmp)` | `Functools.cmp_to_key(block)` | a block for `key=`; it wraps an element in a `KeyWrapper` |
| `@functools.cache`, `@functools.lru_cache(maxsize=32)` | `@Functools.cache`, `@Functools.lru_cache(maxsize=32)`, or `Functools.cache(block)` | a `lru_cache_wrapper`, with `cache_info()`, a named tuple, `cache_clear()` and `cache_parameters()` |
| `@functools.singledispatch`, `@f.register` | `@Functools.singledispatch`, or `Functools.singledispatch(block)` and `f.register(int, block)` | a `singledispatch`, with `register`, `dispatch` and the attribute `registry` |
| `@functools.cached_property` | `@Functools.cached_property` | an attribute computed once per instance |
| `functools.partialmethod(m, 1)` | `Functools.partialmethod(block, 1)` | a method with its first arguments filled in |
| `@functools.singledispatchmethod`, `@m.register` | `@Functools.singledispatchmethod`, `m.register(int, block)` | a method that runs the block registered for its first argument's class |
| `@functools.total_ordering` | `@Functools.total_ordering` | the class, with the three comparisons it lacked; each answers a `Boolean` |
| `@functools.wraps(f)`, `functools.update_wrapper(w, f)` | `@Functools.wraps(block)`, `Functools.update_wrapper(w, block)` | the wrapper, with the wrapped block's name and docstring |

A wrong kind of argument is refused in POOP's words: `Functools.cache(1)` answers `#cache expects a block, got an int`, and `Functools.reduce(lambda a, b: a, [])` answers `#reduce of an empty collection needs an initial value`.

### `Sqlite3`

Python's `sqlite3` module, as a class with no instances ([ADR 136](doc/adr/0136-sqlite3-is-an-injected-class-mirroring-the-sqlite3-module.md)). A database file is opened as `Path` reaches the disk (ADR 111). Python's attributes are attributes, read-only where Python's are (ADR 114).

| Python | POOP | Answers |
|---|---|---|
| `sqlite3.SQLITE_OK`, `sqlite3.PARSE_DECLTYPES`, `sqlite3.sqlite_version`, … | `Sqlite3.SQLITE_OK`, `Sqlite3.PARSE_DECLTYPES`, `Sqlite3.sqlite_version`, … | an `int`, a `str` or a `tuple` attribute; every `SQLITE_*` constant is there |
| `sqlite3.connect(database, timeout=5.0, detect_types=0, isolation_level="DEFERRED", check_same_thread=True, cached_statements=128, uri=False, autocommit=…)` | `Sqlite3.connect(database, timeout=…, …)` | a `Connection`; `database` is a `str`, a `bytes` or a `Path` |
| `conn.execute(sql, params)`, `executemany`, `executescript`, `cursor()` | the same | a `Cursor`; `params` is a `tuple` or a `list`, or a `dict` for named parameters |
| `conn.commit()`, `rollback()`, `close()`, `interrupt()` | the same | `None` |
| `with conn: …` | `With(lambda: conn).do(lambda c: …)` | commits on success, rolls back on failure, leaves the connection open |
| `conn.row_factory`, `text_factory`, `isolation_level`, `autocommit` | the same, assignable | `row_factory` takes `Sqlite3.Row` or a block of `(cursor, row)`; `text_factory` takes `str`, `bytes` or a block of the `bytes` |
| `conn.in_transaction`, `total_changes` | the same | read-only attributes |
| `conn.create_function(name, narg, f, *, deterministic=False)`, `create_collation`, `set_authorizer`, `set_progress_handler`, `set_trace_callback` | the same, with a block | the block is handed POOP values; `None` removes it |
| `conn.create_aggregate(name, n, cls)`, `create_window_function` | the same, with a class | an instance of `cls` answers `step` and `finalize` (and `value` and `inverse` for a window) |
| `conn.backup`, `iterdump`, `serialize`, `deserialize`, `blobopen`, `getlimit`, `setlimit`, `getconfig`, `setconfig` | the same | what Python answers, as POOP values; `blobopen` answers a `Blob` |
| `cur.fetchone()`, `fetchmany(size)`, `fetchall()`, `for row in cur` | the same; `cur.do(lambda row: …)` | a row is a `tuple`, or what the row factory answered; a cursor is its own iterator |
| `cur.description`, `lastrowid`, `rowcount`, `connection` | the same | read-only attributes; `arraysize` and `row_factory` are assignable |
| `row["name"]`, `row[0]`, `row[0:2]`, `x in row`, `row.keys()`, `len(row)` | `row.at("name")`, `row.at(0)`, `row.slice(0, 2)`, `row.includes(x)`, `row.keys()`, `row.len()` | a `Sqlite3.Row`'s columns, by name in any case or by position; a name or a position it does not have is an `IndexError` |
| `blob.read()`, `write`, `seek`, `tell`, `close`, `blob[0]`, `blob[0] = 1`, `blob[0:2]`, `with blob` | the same; `blob.at(0)`, `blob.at_put(0, 1)`, `blob.slice(0, 2)`, `With` | the column's bytes, read and written in place |
| `sqlite3.register_adapter(cls, f)`, `register_converter(name, f)` | the same, with a block | a program's class crosses into SQLite as what the block answers, and back as what the converter answers |
| `sqlite3.Date`, `Time`, `Timestamp`, `Binary`, `DateFromTicks`, … | `Sqlite3.Date`, … | `Date`, `Time`, `DateTime`, `memoryview`, and their values |
| `except sqlite3.IntegrityError as e: e.sqlite_errorname` | `.except_(Sqlite3.IntegrityError, lambda e: e.sqlite_errorname)` | the mirrors of `sqlite3`'s ten exceptions, also on a connection (`conn.Error`) |
| `conn.load_extension(path)`, `enable_load_extension` | none | an extension is native code loaded into the interpreter |
| `sqlite3.connect(db, factory=C)`, `PrepareProtocol` | none | they take a native subclass, or `__conform__`, which a program cannot write |

A wrong kind of argument is refused in POOP's words: `Sqlite3.connect(5)` answers `#connect's database must be a str, a bytes or a path, got an int`, and `conn.execute("SELECT ?", 5)` answers `#execute's parameters must be a tuple, a list or a dict, got an int`. SQLite's own sentences pass through, as the mirror of `sqlite3`'s class: `OperationalError: no such table: t`.

### `Html`

Python's `html` module, as a class with no instances ([ADR 132](doc/adr/0132-html-is-an-injected-class-mirroring-the-html-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `html.escape(s)`, `html.escape(s, quote=False)` | `Html.escape(s)`, `Html.escape(s, quote=False)` | a `str` with `&`, `<` and `>` replaced, and `"` and `'` too unless `quote` is `False` |
| `html.unescape(s)` | `Html.unescape(s)` | a `str` with every named and numeric character reference replaced |
| `class P(html.parser.HTMLParser)` | `class P(Html.parser.HTMLParser)` | a parser that sends itself `handle_starttag(tag, attrs)`, `handle_endtag`, `handle_startendtag`, `handle_data`, `handle_entityref`, `handle_charref`, `handle_comment`, `handle_decl`, `handle_pi` and `unknown_decl`; `attrs` is a `list` of `(name, value)` tuples, `value` `None` for an attribute without one ([ADR 361](doc/adr/0361-html-holds-parser-and-entities.md)) |
| `p.feed(data)`, `p.close()`, `p.reset()`, `p.getpos()`, `p.get_starttag_text()`, `p.set_cdata_mode(elem)`, `p.clear_cdata_mode()` | the same | `None`; `getpos` a `(line, column)` tuple; `get_starttag_text` a `str` |
| `html.entities.html5`, `name2codepoint`, `codepoint2name`, `entitydefs` | the same on `Html.entities` | Python's tables, as a `dict` |

A wrong kind of argument is refused in POOP's words: `Html.escape(5)` answers `#escape expects a str, got an int`, and `Html.escape("<", quote="yes")` answers `#escape's quote must be a bool, got a str`; an `int` is taken as Python takes one ([ADR 252](doc/adr/0252-a-flag-takes-an-int-as-python-s-do.md)).

`goahead`, `updatepos` and the `parse_*` methods of `HTMLParser` have no POOP form: Python's source marks them internal.

### `Shlex`

Python's `shlex` module, as a class with no instances ([ADR 133](doc/adr/0133-shlex-is-an-injected-class-mirroring-the-shlex-module.md)). Nothing in it runs a command.

| Python | POOP | Answers |
|---|---|---|
| `shlex.split(s, comments=False, posix=True)` | `Shlex.split(s, comments=False, posix=True)` | a `list` of `str`s, the words of `s` as a shell reads them |
| `shlex.quote(s)` | `Shlex.quote(s)` | a `str` a shell reads back as the one word `s` |
| `shlex.join(words)` | `Shlex.join(words)` | a `str`, each `str` of the collection quoted and joined by spaces |

A wrong kind of argument is refused in POOP's words: `Shlex.split(None)` answers `#split expects a str, got a NoneType`, `Shlex.split("a", comments="yes")` answers `#split's comments must be a bool, got a str`, and `Shlex.join(["a", 1])` answers `#join's split_command must hold strs, got an int`. A text `split` cannot read keeps `shlex`'s sentence: `Shlex.split("a 'b")` is `ValueError: No closing quotation`.

`shlex.shlex`, the lexer read token by token, has no POOP form.

### `Graphlib`

Python's `graphlib` module, as a class with no instances ([ADR 134](doc/adr/0134-graphlib-is-an-injected-class-mirroring-the-graphlib-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `TopologicalSorter(graph)`, `TopologicalSorter()` | `Graphlib.TopologicalSorter(graph)`, `Graphlib.TopologicalSorter()` | a `TopologicalSorter`; `graph` is a `dict` from a node to a collection of its predecessors |
| `ts.add(node, *predecessors)`, `ts.prepare()`, `ts.done(*nodes)` | the same | `None` |
| `ts.get_ready()` | the same | a `tuple` of the nodes whose predecessors are all done |
| `ts.is_active()`, `bool(ts)` | `ts.is_active()` | a `bool` |
| `ts.static_order()` | the same | a one-shot `static_order` iterator over every node, predecessors first |
| `except CycleError as err` | `except_(Graphlib.CycleError, lambda e: …)` | a `ValueError`: `except_(ValueError, …)` catches it too; `e.message()` reads `nodes are in a cycle: ['a', 'b', 'a']` |

A node is the POOP object the program gave, so `get_ready` answers the objects `add` was sent. `graphlib`'s refusals keep their sentence, with each method named as a POOP message: `Graphlib.TopologicalSorter().get_ready()` is `ValueError: #prepare must be sent first`. A graph that is not a `dict` is refused in POOP's words: `#TopologicalSorter's graph must be a dict, got a list`.

### `Pprint`

Python's `pprint` module, as a class with no instances ([ADR 135](doc/adr/0135-pprint-is-an-injected-class-mirroring-the-pprint-module.md)). A value is laid out with each element shown as `x.repr()` shows it, and a container that holds itself as `[...]` or `{...}`.

| Python | POOP | Answers |
|---|---|---|
| `pprint.pprint(obj, indent=1, width=80, depth=None, *, compact, expand, sort_dicts, underscore_numbers)` | `Pprint.pprint(obj, …)` | `None`, after printing to the console |
| `pprint.pp(obj, …)` | `Pprint.pp(obj, …)` | the same, with `sort_dicts=False` |
| `pprint.pformat(obj, …)` | `Pprint.pformat(obj, …)` | the `str` `pprint` would print |
| `pprint.saferepr(obj)` | `Pprint.saferepr(obj)` | a `str` on one line |
| `pprint.isreadable(obj)`, `pprint.isrecursive(obj)` | `Pprint.isreadable(obj)`, `Pprint.isrecursive(obj)` | a `bool` |
| `pprint.PrettyPrinter(indent=4, width=40)` | `Pprint.PrettyPrinter(indent=4, width=40)` | a `PrettyPrinter`, answering `pprint`, `pformat`, `isreadable`, `isrecursive` and `format(object, context, maxlevels, level)`, which a subclass overrides to show a value its own way |
| `pprint.pprint(obj, stream=f)` | none | POOP prints to the console only |

A wrong kind of setting is refused in POOP's words: `Pprint.pformat(1, width="x")` answers `#pformat's width must be an int, got a str`, and `Pprint.pprint(1, compact="yes")` answers `#pprint's compact must be a bool, got a str`. A wrong value keeps `pprint`'s sentence with the message in front: `Pprint.pformat(1, indent=-1)` is `ValueError: #pformat's indent must be >= 0`.

### `HTTPStatus` and `HTTPMethod`

Python's `http` package, as the two enums a program imports from it ([ADR 137](doc/adr/0137-http-status-and-http-method-are-injected-under-their-own-names.md)). Their members are CPython's own, aliases included, and they answer every message of `IntEnum` and `StrEnum`.

| Python | POOP | Answers |
|---|---|---|
| `HTTPStatus.OK`, `HTTPStatus(404)` | the same | a member, an `int`; a value no member holds is `ValueError: 999 is not a valid HTTPStatus` |
| `s.phrase`, `s.description` | the same | attributes: the `str` CPython carries for the status |
| `s.is_informational`, `s.is_success`, `s.is_redirection`, `s.is_client_error`, `s.is_server_error` | the same | attributes: a `bool` for the status's class |
| `HTTPMethod.GET`, `HTTPMethod("POST")` | the same | a member, a `str` |
| `m.description` | the same | an attribute: the `str` CPython carries for the method |
| `len(HTTPStatus)`, `s in HTTPStatus` | `HTTPStatus.len()`, `HTTPStatus.includes(s)` | as on every enum |

### `Colorsys`

Python's `colorsys` module, as a class with no instances ([ADR 116](doc/adr/0116-colorsys-is-an-injected-class-mirroring-the-colorsys-module.md)). Nothing is added to `float` or `tuple`, since Python's have no colour conversion.

| Python | POOP | Answers |
|---|---|---|
| `colorsys.rgb_to_hsv(r, g, b)`, `hsv_to_rgb(h, s, v)` | `Colorsys.rgb_to_hsv(r, g, b)`, `Colorsys.hsv_to_rgb(h, s, v)` | a `tuple` of three numbers |
| `colorsys.rgb_to_hls(r, g, b)`, `hls_to_rgb(h, l, s)` | the same, on `Colorsys` | a `tuple` of three numbers |
| `colorsys.rgb_to_yiq(r, g, b)`, `yiq_to_rgb(y, i, q)` | the same, on `Colorsys` | a `tuple` of three numbers |

Each coordinate is an `int`, a `float`, a `bool`, a `Decimal` or a `Fraction` ([ADR 314](doc/adr/0314-cmath-and-colorsys-take-a-decimal-and-a-fraction.md)), and each answer keeps the kind `colorsys` answers: `Colorsys.rgb_to_hsv(1, 0, 0)` is `(0.0, 1.0, 1)`, as in Python. `ONE_THIRD`, `ONE_SIXTH` and `TWO_THIRD`, outside `colorsys.__all__`, are not mirrored. A coordinate of another kind is refused in POOP's words: `Colorsys.rgb_to_hsv("1", 0, 0)` answers `#rgb_to_hsv expects a real number, got a str`. A `Decimal` that `colorsys` scales by a `float` is a `TypeError`, as in Python.

### `Calendar`

Python's `calendar` module, as a class with no instances ([ADR 117](doc/adr/0117-calendar-is-an-injected-class-mirroring-the-calendar-module.md)). Nothing is added to `int`, since Python's has no calendar method.

| Python | POOP | Answers |
|---|---|---|
| `calendar.isleap(y)`, `leapdays(y1, y2)` | `Calendar.isleap(y)`, `Calendar.leapdays(y1, y2)` | a `bool`, an `int` |
| `calendar.weekday(y, m, d)`, `monthrange(y, m)` | the same, on `Calendar` | a `Calendar.Day`; a `tuple` of a `Day` and the month's length |
| `calendar.monthcalendar(y, m)` | the same, on `Calendar` | a `list` of weeks, each a `list` of seven `int`s |
| `calendar.month(y, m, w, l)`, `calendar(y, w, l, c, m)`, `weekheader(n)` | the same, on `Calendar` | a `str` |
| `calendar.prmonth(y, m)`, `prcal(y)` | the same, on `Calendar` | `None`; the layout is printed |
| `calendar.setfirstweekday(d)`, `firstweekday()` | the same, on `Calendar` | `None`, an `int`; module-wide, as in Python |
| `calendar.timegm(t)` | `Calendar.timegm((1970, 1, 2, 0, 0, 0))` | an `int`; `t` is a `tuple` or `list` of `int`s |
| `calendar.month_name`, `month_abbr`, `day_name`, `day_abbr`, `standalone_month_name`, `standalone_month_abbr` | the same, on `Calendar` | a `tuple` of `str`, attributes |
| `calendar.MONDAY` … `SUNDAY`, `JANUARY` … `DECEMBER`, `Day`, `Month` | the same, on `Calendar` | POOP `IntEnum` members and classes, attributes |
| `calendar.IllegalMonthError`, `IllegalWeekdayError` | the same, on `Calendar` | exception classes, under `ValueError` (and `IndexError` for a month) |
| `calendar.Calendar(fwd)`, `TextCalendar(fwd)`, `HTMLCalendar(fwd)` | `Calendar.Calendar(fwd)`, `Calendar.TextCalendar(fwd)`, `Calendar.HTMLCalendar(fwd)` | a calendar object; a subclass's own `formatday`, `formatweek`, `iterweekdays` and the rest lay out the whole ([ADR 317](doc/adr/0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md)) |
| `cal.firstweekday`, `cal.firstweekday = 6` | the same | an `int` attribute, read and assigned |
| `cal.itermonthdays(y, m)`, `itermonthdays2` … `itermonthdays4`, `iterweekdays()` | the same | a one-shot iterator named after the message |
| `cal.monthdayscalendar(y, m)`, `monthdays2calendar`, `yeardayscalendar(y, w)`, `yeardays2calendar` | the same | nested `list`s |
| `text.formatmonth(y, m)`, `formatyear(y)`, `formatweek(week, w)`, `formatday(d, wd, w)`, … | the same, on a `TextCalendar` | a `str`; `prmonth`, `pryear` and `prweek` print |
| `html.formatmonth(y, m)`, `formatyear(y)`, … | the same, on an `HTMLCalendar` | a `str`; `formatyearpage` and `formatmonthpage` answer `bytes` |
| `html.cssclasses`, `cssclass_noday`, … | the same | attributes, read and assigned |

`LocaleTextCalendar`, `LocaleHTMLCalendar` and the three methods that answer `datetime.date`s, `itermonthdates`, `monthdatescalendar` and `yeardatescalendar`, are not mirrored. A wrong kind of argument is refused in POOP's words: `Calendar.isleap("2028")` answers `#isleap's year must be an int, got a str`. A wrong value raises `calendar`'s own exception and sentence: `Calendar.monthrange(2026, 13)` is `IllegalMonthError: bad month number 13; must be 1-12`.
### `Unicodedata`

Python's `unicodedata` module, as a class with no instances ([ADR 118](doc/adr/0118-unicodedata-is-an-injected-class-mirroring-the-unicodedata-module.md)). Nothing is added to `str`, since Python's has no Unicode database method.

| Python | POOP | Answers |
|---|---|---|
| `unicodedata.name(c, default)`, `lookup(name)` | `Unicodedata.name(c, default)`, `Unicodedata.lookup(name)` | a `str`, or the default; `Unicodedata.name()` with no argument answers `Unicodedata` |
| `unicodedata.normalize(form, s)`, `is_normalized(form, s)` | the same, on `Unicodedata` | a `str`, a `bool` |
| `unicodedata.category(c)`, `bidirectional(c)`, `decomposition(c)`, `east_asian_width(c)`, `block(c)`, `grapheme_cluster_break(c)`, `indic_conjunct_break(c)` | the same, on `Unicodedata` | a `str` |
| `unicodedata.combining(c)`, `mirrored(c)` | the same, on `Unicodedata` | an `int` |
| `unicodedata.decimal(c, default)`, `digit(c, default)`, `numeric(c, default)` | the same, on `Unicodedata` | an `int` or a `float`, or the default |
| `unicodedata.isxidstart(c)`, `isxidcontinue(c)`, `extended_pictographic(c)` | the same, on `Unicodedata` | a `bool` |
| `unicodedata.iter_graphemes(s, start, end)` | the same, on `Unicodedata` | a `GraphemeBreakIterator` of `Segment`s; `seg.start` and `seg.end` are attributes, and a segment prints as its text |
| `unicodedata.unidata_version`, `ucd_3_2_0`, `UCD` | the same, on `Unicodedata` | attributes; `ucd_3_2_0` answers the database functions for Unicode 3.2.0 and has `unidata_version` as an attribute |

A character is a `str` of one character. A wrong kind of argument is refused in POOP's words: `Unicodedata.category("ab")` answers `#category expects a str of one character, got a str of length 2`. A wrong value raises `unicodedata`'s own exception and sentence: `Unicodedata.name("\x00")` is `ValueError: no such name`, and `Unicodedata.lookup("NOPE")` is `KeyError: undefined character name 'NOPE'`.
### `Difflib`

Python's `difflib` module, as a class with no instances ([ADR 119](doc/adr/0119-difflib-is-an-injected-class-mirroring-the-difflib-module.md)). Nothing is added to `str` or `list`, since Python's have no diff method.

| Python | POOP | Answers |
|---|---|---|
| `difflib.get_close_matches(word, words, n, cutoff)` | the same, on `Difflib` | a `list` of the closest words |
| `difflib.ndiff(a, b, linejunk, charjunk)` | `Difflib.ndiff(a, b, lambda line: …, lambda ch: …)` | an `ndiff` iterator of `str` |
| `difflib.unified_diff(a, b, fromfile, tofile, …, n, lineterm, *, color)`, `context_diff(…)` | the same, on `Difflib` | a `unified_diff` or `context_diff` iterator of `str` |
| `difflib.diff_bytes(difflib.unified_diff, a, b, …)` | `Difflib.diff_bytes(Difflib.unified_diff, a, b, …)` | a `diff_bytes` iterator of `bytes` |
| `difflib.restore(delta, which)` | the same, on `Difflib` | a `restore` iterator of `str` |
| `difflib.IS_CHARACTER_JUNK(ch)`, `IS_LINE_JUNK(line, pat)` | the same, on `Difflib`; `pat` is an `Re.compile(…)` pattern | a `bool` |
| `difflib.SequenceMatcher(isjunk, a, b, autojunk)` | `Difflib.SequenceMatcher(lambda x: …, a, b, autojunk)` | a matcher; `a` and `b` are a `str`, a `list` or a `tuple` |
| `sm.ratio()`, `quick_ratio()`, `real_quick_ratio()` | the same | a `float` |
| `sm.find_longest_match(alo, ahi, blo, bhi)`, `get_matching_blocks()` | the same | a `Match`, a `list` of `Match`es |
| `sm.get_opcodes()`, `get_grouped_opcodes(n)` | the same | a `list` of `(tag, i1, i2, j1, j2)` `tuple`s; an iterator of such `list`s |
| `sm.set_seqs(a, b)`, `set_seq1(a)`, `set_seq2(b)` | the same | `None` |
| `sm.a`, `sm.b`, `sm.b2j`, `sm.bjunk`, `sm.bpopular`, … | the same | read-only attributes |
| `difflib.Match(a, b, size)`, `m.a`, `m.b`, `m.size` | `Difflib.Match(a, b, size)`, the same | a named `tuple`; its fields are read-only attributes |
| `difflib.Differ(linejunk, charjunk).compare(a, b)` | the same, on `Difflib` | a `compare` iterator of `str`; `linejunk` and `charjunk` are attributes |
| `difflib.HtmlDiff(…).make_file(a, b, …)`, `make_table(a, b, …)` | the same, on `Difflib` | a `str` of HTML |

A wrong kind of argument is refused in POOP's words: `Difflib.ndiff("a", ["b"])` answers `#ndiff expects a as a list of strs, got a str`. A wrong value raises `difflib`'s own exception and sentence: `Difflib.get_close_matches("a", ["a"], 0)` is `ValueError: n must be > 0: 0`.

### `Urllib`

Python's `urllib` package, as a class with no instances whose modules are attributes ([ADR 138](doc/adr/0138-urllib-is-an-injected-class-and-urllib-parse-its-attribute.md)). This section is `Urllib.parse`; `request`, `error` and `robotparser` reach the network and follow. Nothing is added to `str`, since Python's has none of these methods.

| Python | POOP | Answers |
|---|---|---|
| `urllib.parse.urlparse(url, scheme, allow_fragments, *, missing_as_none)`, `urlsplit(...)` | `Urllib.parse.urlparse(...)`, `Urllib.parse.urlsplit(...)` | a `ParseResult` or `SplitResult`, a named tuple; from a `bytes` URL, the `...Bytes` twin |
| `r.scheme`, `r.netloc`, `r.path`, `r.query`, ..., `r.username`, `r.password`, `r.hostname`, `r.port` | the same | attributes; `port` raises `ValueError: Port out of range 0-65535` as in Python |
| `r.geturl()`, `r.encode()`, `r.decode()`, `r._replace(...)` | `r.geturl()`, `r.encode()`, `r.decode()`, `r.replace(...)` | the URL again, the `bytes` or `str` twin, a changed copy |
| `urlunparse(parts, *, keep_empty)`, `urlunsplit(parts, *, keep_empty)`, `urljoin(base, url)`, `urldefrag(url, *, missing_as_none)` | the same, on `Urllib.parse`; a URL split with `missing_as_none=True` is put back with its empty `?` and `#` | a `str` or `bytes` URL; `urldefrag` a `DefragResult` |
| `urlencode(query, doseq, safe, encoding, errors, quote_via)` | the same | a `str`; `query` is a `dict` or a collection of pairs, `quote_via` a block of four arguments |
| `parse_qs(qs, ...)`, `parse_qsl(qs, ...)` | the same | a `dict` of `list`s, a `list` of pairs |
| `quote`, `quote_plus`, `quote_from_bytes`, `unquote`, `unquote_plus`, `unquote_to_bytes` | the same | a `str`, or a `bytes` from `unquote_to_bytes` |
| `urllib.parse.ParseResult` and the five other result classes | `Urllib.parse.ParseResult`, ... | attributes: the classes themselves |

A wrong kind of argument is refused in POOP's words: `Urllib.parse.urlparse(1)` answers `#urlparse's url must be a str or a bytes, got an int`. A value `urllib.parse` refuses raises its own exception and sentence: `Urllib.parse.parse_qs("a", strict_parsing=True)` is `ValueError: bad query field: 'a'`, and `Urllib.parse.urljoin("a", b"b")` is `TypeError: Cannot mix str and non-str arguments`.

### `Struct`

Python's `struct.Struct`, with the rest of `struct` on its class side ([ADR 129](doc/adr/0129-struct-is-the-struct-type-and-carries-the-struct-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `struct.Struct(fmt)` | `Struct(fmt)` | a `Struct`; `fmt` is a `str` or a `bytes` |
| `s.size` | the same, a read-only attribute | an `int` |
| `s.format` | none: `s.format` is `object`'s `format()` builtin (ADR 114); `s.print()` shows `Struct('>I')` | |
| `s.pack(v1, v2)`, `struct.pack(fmt, v1, v2)` | `s.pack(v1, v2)`, `Struct.pack(fmt, v1, v2)` | a `bytes` |
| `s.unpack(buf)`, `struct.unpack(fmt, buf)` | `s.unpack(buf)`, `Struct.unpack(fmt, buf)` | a `tuple` of `int`, `float`, `bool` and `bytes` |
| `s.unpack_from(buf, offset)`, `struct.unpack_from(fmt, buf, offset)` | the same, through `s` or `Struct` | a `tuple` |
| `s.iter_unpack(buf)`, `struct.iter_unpack(fmt, buf)` | the same, through `s` or `Struct` | a one-shot iterator of `tuple`s, which answers every collection message |
| `s.pack_into(buf, offset, v)`, `struct.pack_into(fmt, buf, offset, v)` | the same, through `s` or `Struct` | `None`; `buf` is a `bytearray`, an `array`, an `Mmap` or a writable `memoryview`, changed in place |
| `struct.calcsize(fmt)` | `Struct.calcsize(fmt)` | an `int` |
| `except struct.error` | `.except_(Struct.error, …)` | the exception `struct` raises for a bad format, a buffer of the wrong size or a value out of range |

A buffer is any of `bytes`, `bytearray`, `memoryview`, `Array` and `Mmap`, here and wherever Python takes a bytes-like object ([ADR 340](doc/adr/0340-an-argument-takes-every-kind-python-takes.md)). A wrong kind of argument is refused in POOP's words: `Struct(5)` answers `#Struct expects a format as a str or a bytes, got an int`, and `Struct.unpack("<I", "abcd")` answers `#unpack expects a buffer of bytes, got a str`. A wrong value keeps `struct`'s own sentence, raised as `Struct.error`: `Struct.unpack("<I", b"x")` is `error: unpack requires a buffer of 4 bytes`.

### `Array`

Python's `array.array`, with the rest of `array` on its class side ([ADR 130](doc/adr/0130-array-is-the-array-type-and-carries-the-array-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `array(typecode)`, `array(typecode, initializer)` | `Array(typecode)`, `Array(typecode, initializer)` | an `array`; the initializer is a collection, a `bytes`, a `bytearray`, a `memoryview`, another array, or a `str` for `u` and `w` |
| `array.typecodes`, `array.ArrayType` | `Array.typecodes`, `Array.ArrayType` | a `tuple` of `str`, and `Array` itself |
| `a.typecode`, `a.itemsize` | the same, read-only attributes | a `str`, an `int` |
| `a[i]`, `a[i] = x`, `a[i:j]`, `len(a)`, `x in a`, `reversed(a)` | `a.at(i)`, `a.at_put(i, x)`, `a.slice(i, j)`, `a.len()`, `a.includes(x)`, `a.reversed()` | as on `list`; a slice and `reversed` answer an `array` |
| `a + b`, `a * n`, `a += b`, `a *= n`, `a == b`, `a < b` | the same | `+` and `+=` take an array of the same type code |
| `a.append(x)`, `a.insert(i, x)`, `a.extend(xs)`, `a.pop(i)`, `a.remove(x)`, `a.clear()`, `a.reverse()` | the same | as on `list` |
| `a.count(x)`, `a.index(x, start, stop)` | the same | an `int` |
| `a.tolist()`, `a.fromlist(xs)` | the same | a `list`; `fromlist` takes a `list` |
| `a.tobytes()`, `a.frombytes(b)`, `a.byteswap()` | the same | a `bytes`; `frombytes` takes any byte-like |
| `a.tounicode()`, `a.fromunicode(s)` | the same | a `str`, on an array of type code `u` or `w` |
| `a.tofile(f)`, `a.fromfile(f, n)` | the same, with a `File` that `Path.open` opened in binary mode | `None` |
| `a.buffer_info()` | the same | a `tuple` of the address and the length |
| `sum(a)`, `sorted(a)`, `for x in a` | `a.sum()`, `a.sorted()`, `a.do(…)` | every collection message: `map`, `filter`, `reduce`, `min`, `max`, `any`, `all` and the rest |

An element is an `int`, a `float`, a `complex` or a one-character `str`, by the type code. A wrong kind is refused in POOP's words: `Array("i").append("x")` answers `#append expects an int for an array of typecode 'i', got a str`, and `Array("i").tounicode()` answers `#tounicode is answered by an array of typecode 'u' or 'w' only, got typecode 'i'`. A value out of range keeps CPython's sentence: `Array("b", [300])` is `OverflowError: signed char is greater than maximum`.

### `Urllib.request`, `Urllib.error` and `Urllib.robotparser`

`urllib`'s modules that reach the network, as attributes of `Urllib` ([ADR 139](doc/adr/0139-urllib-request-reaches-the-network-as-python-does.md)). Nothing confines them.

| Python | POOP | Answers |
|---|---|---|
| `urlopen(url, data, timeout)` | `Urllib.request.urlopen(url, data, timeout)` | an `HTTPResponse`, or an `addinfourl` for `file:` and `data:`; `url` is a `str` or a `Request`, `data` a `bytes`; `context` an `SSLContext` or none |
| `r.read(n)`, `r.readline()`, `r.readlines()`, `for line in r` | the same, and `r.do(...)` | `bytes`; a response walks its lines with every collection message |
| `with urlopen(url) as r:` | `With(lambda: Urllib.request.urlopen(url)).do(lambda r: ...)` | the response, closed after the block |
| `r.status`, `r.reason`, `r.version`, `r.length`, `r.headers`, `r.url`, `r.closed` | the same | attributes |
| `r.getheader(name, default)`, `r.getheaders()`, `r.getcode()`, `r.geturl()`, `r.info()`, `r.fileno()` | the same | a `str`, a `list` of pairs, an `int`, a `str`, an `HTTPMessage`, an `int` |
| `r.headers["Content-Type"]`, `name in r.headers` | `r.headers.at("Content-Type")`, `r.headers.includes(name)` | any case; a missing name answers `None`, and `get_all` answers every value of a repeated one |
| `Request(url, data, headers, origin_req_host, unverifiable, method)` | `Urllib.request.Request(...)` | a request; `full_url`, `type`, `host`, `selector`, `data`, `method`, `headers` are attributes, `headers` the `dict` the request keeps, and `full_url`, `data`, `method` and `headers` may be assigned; a subclass's own `get_method` is the method sent |
| `urlretrieve(url, filename, reporthook, data)` | the same | a tuple of the file's name and its `HTTPMessage`; `filename` is a `str` or a `Path`, `reporthook` a block of three arguments |
| `urlcleanup()`, `pathname2url(p)`, `url2pathname(u)`, `getproxies()` | the same | as in Python |
| `except HTTPError as e:` | `.except_(Urllib.error.HTTPError, lambda e: ...)` | `e.code`, `e.msg`, `e.reason`, `e.headers`, `e.hdrs`, `e.url`, `e.fp` are attributes; `e.read()`, `e.getcode()`, `e.geturl()`, `e.info()` are messages |
| `URLError`, `ContentTooShortError` | `Urllib.error.URLError`, `Urllib.error.ContentTooShortError` | `URLError` under `OSError`, `e.reason`, with Python's sentence, `<urlopen error …>`; `ContentTooShortError` under `URLError`, `e.content` |
| `RobotFileParser(url)` | `Urllib.robotparser.RobotFileParser(url)` | `set_url`, `read`, `parse`, `can_fetch`, `mtime`, `modified`, `crawl_delay`, `request_rate`, `site_maps` |
| `build_opener(*handlers)`, `OpenerDirector()`, `o.open(url, data, timeout)`, `o.add_handler(h)`, `o.addheaders` | `Urllib.request.build_opener(...)`, the same | an opener, and the response it answers ([ADR 364](doc/adr/0364-urllib-request-holds-openers-a-program-extends.md)) |
| `install_opener(o)` | the same | none; `urlopen` asks `o` from then on, and Python's own again after `install_opener(None)` |
| `class H(BaseHandler)`, `def foo_open(self, req)`, `http_request`, `http_response`, `http_error_404` | `class H(Urllib.request.BaseHandler)`, the same | a handler, which an opener asks by the name of its messages |
| `HTTPCookieProcessor(jar)`, `ProxyHandler(proxies)`, `HTTPRedirectHandler`, `HTTPSHandler(context=c)` and the other handlers | `Urllib.request.HTTPCookieProcessor(jar)` and the others | the same handlers, which a program extends |
| `HTTPPasswordMgr()`, `HTTPPasswordMgrWithDefaultRealm()`, `HTTPPasswordMgrWithPriorAuth()`, `HTTPBasicAuthHandler(m)`, `HTTPDigestAuthHandler(m)` | the same, on `Urllib.request` | `m.add_password(realm, uri, user, passwd)`; the handler answers a server that asks for it |

A wrong kind of argument is refused in POOP's words: `Urllib.request.urlopen("https://x.org", "a")` answers `#urlopen's data must be a bytes or none, got a str — encode a query first, as in Urllib.parse.urlencode(d).encode()`. A URL Python cannot open raises its own sentence: `Urllib.request.urlopen("nope")` is `ValueError: unknown url type: 'nope'`.

### `Http.client` and `Http.cookies`

Python's `http` package, as a class with no instances whose modules and enums are attributes ([ADR 140](doc/adr/0140-http-is-an-injected-class-holding-client-and-cookies.md)). `Http.HTTPStatus` and `Http.HTTPMethod` are `HTTPStatus` and `HTTPMethod`.

| Python | POOP | Answers |
|---|---|---|
| `HTTPConnection(host, port, timeout, source_address, blocksize)` | `Http.client.HTTPConnection(...)` | a connection; nothing is sent until the first request. `host`, `port`, `timeout`, `debuglevel`, `default_port`, `blocksize` and `max_response_headers` are attributes, the last five of which may be assigned. A program's subclass overrides what the connection sends itself, as in Python ([ADR 332](doc/adr/0332-a-session-sends-itself-what-a-program-s-class-overrides.md)) |
| `HTTPSConnection(host, port, *, timeout, source_address, context, blocksize)` | `Http.client.HTTPSConnection(...)` | the same over TLS; `context` an `SSLContext` or none; none verifies the host with the system's certificates, as Python's does |
| `parse_headers(fp)` | `Http.client.parse_headers(fp)` | the `HTTPMessage` of the headers a file opened as bytes holds, up to the first empty line |
| `conn.request(method, url, body, headers)` | the same | none; `body` is a `str` or a `bytes`, `headers` a `dict` of `str` |
| `conn.getresponse()` | the same | the `HTTPResponse` `Urllib.request.urlopen` answers |
| `putrequest`, `putheader`, `endheaders`, `send`, `connect`, `close`, `set_tunnel`, `set_debuglevel`, `get_proxy_response_headers` | the same | none, or the tunnel's `HTTPMessage`; what goes on the socket is a `bytes` |
| `http.client.responses`, `HTTP_PORT`, `HTTPS_PORT` | `Http.client.responses`, ... | a `dict` from `HTTPStatus` to phrase, read by the code too (`.at(404)`), `80`, `443` |
| `except http.client.HTTPException` and its thirteen subclasses | `.except_(Http.client.HTTPException, ...)` | the mirrors, in Python's tree; `IncompleteRead` has `partial` and `expected`, `BadStatusLine` `line`. `RemoteDisconnected` is a `BadStatusLine` only: a mirror has one parent |
| `SimpleCookie(input)`, `BaseCookie(input)` | `Http.cookies.SimpleCookie(input)`, ... | a jar; `input` is a header `str` or a `dict` |
| `jar1 == jar2`, `jar \| {...}`, `bool(jar)`, `isinstance(jar, dict)` | the same, and `jar.is_instance(dict)` | as a `dict` answers; `\|` answers a plain `dict` ([ADR 337](doc/adr/0337-what-python-counts-as-a-dict-a-path-or-a-base-counts-as-one.md)) |
| `jar[key]`, `jar[key] = value`, `key in jar` | `jar.at(key)`, `jar.at_put(key, value)`, `jar.includes(key)` | a `Morsel`; `value` is a `str` or a `Morsel` |
| `jar.load`, `output`, `value_decode`, `value_encode`, `keys`, `values`, `items`, `get`, `pop`, `popitem`, `setdefault`, `update`, `clear`, `copy`, `len(jar)` | the same, and `jar.len()` | as in Python |
| `Morsel()`, `m.key`, `m.value`, `m.coded_value` | `Http.cookies.Morsel()`, the same | attributes |
| `m["path"] = "/"`, `m["path"]` | `m.at_put("path", "/")`, `m.at("path")` | the attribute; a flag such as `secure` takes `True` |
| `m.set`, `isReservedKey`, `output`, `OutputString`, `update`, `copy`, `keys`, `values`, `items`, `get`, `pop`, `popitem`, `setdefault`, `clear` | the same | as in Python |
| `js_output` | none | deprecated in Python 3.15, for removal in 3.19 |
| `except CookieError` | `.except_(Http.cookies.CookieError, ...)` | under `Exception`: `Illegal key 'a b'` |

A wrong kind of argument is refused in POOP's words: `Http.client.HTTPConnection("x.org").send("a")` answers `#send's data must be a bytes, got a str`. A value `http.client` refuses raises its own class and sentence: `Http.client.HTTPConnection("x.org:port")` is `InvalidURL: nonnumeric port: 'port'`.

### `Http.cookiejar`

Python's `http.cookiejar`, as a class with no instances, whole but for the expressions `CookieJar` holds ([ADR 365](doc/adr/0365-http-holds-cookiejar.md)).

| Python | POOP | Answers |
|---|---|---|
| `CookieJar(policy)`, `for c in jar`, `len(jar)` | `Http.cookiejar.CookieJar(policy)`, `jar.do(...)`, `jar.len()` | a jar, a collection of `Cookie`s |
| `jar.extract_cookies(response, request)`, `jar.make_cookies(...)`, `jar.add_cookie_header(request)` | the same | none, a `list` of cookies, none |
| `jar.set_cookie(c)`, `jar.set_cookie_if_ok(c, request)`, `jar.clear(domain, path, name)`, `jar.clear_session_cookies()`, `jar.clear_expired_cookies()` | the same | none; a `KeyError` for a cookie the jar has none of |
| `LWPCookieJar(filename)`, `MozillaCookieJar(filename)`, `save`, `load`, `revert` | the same, on `Http.cookiejar` | a jar kept in a file; `filename` is a `str` or a `Path`; `LoadError`, under `OSError`, for a file of another format |
| `c.name`, `c.value`, `c.domain`, `c.path`, `c.expires` and the others | the same | attributes, which may be assigned |
| `c.is_expired(now)`, `c.has_nonstandard_attr(name)`, `get_nonstandard_attr`, `set_nonstandard_attr` | the same | a `bool`, a `bool`, the value, none |
| `class P(DefaultCookiePolicy)`, `def set_ok(self, cookie, request)` | `class P(Http.cookiejar.DefaultCookiePolicy)`, the same | a policy, which says what a jar keeps and sends back |

### `Http.server`

Python's `http.server`, as an attribute of `Http` ([ADR 146](doc/adr/0146-http-server-serves-requests-through-a-program-s-handler-class.md)). A server reaches the network as Python's does, with no sandbox.

| Python | POOP | Answers |
|---|---|---|
| `class H(BaseHTTPRequestHandler): def do_GET(self): ...` | `class H(Http.server.BaseHTTPRequestHandler): ...` | a handler; a method the class lacks answers `501`, as in Python |
| `HTTPServer(address, H)`, `ThreadingHTTPServer(address, H)` | `Http.server.HTTPServer(address, H)`, ... | a server, listening; `address` is a `(str, int)` tuple; a context manager for `With` |
| `serve_forever(poll_interval)`, `handle_request()`, `shutdown()`, `server_close()`, `fileno()` | the same; `shutdown` waits until a `serve_forever` running on a `Threading.Thread` stops, as in Python (ADR 231) | none, or the socket's number |
| `server.server_address`, `server_name`, `server_port`, `timeout`, `socket`, `RequestHandlerClass` | the same | attributes; the last three may be assigned |
| `self.command`, `path`, `request_version`, `requestline`, `headers`, `client_address`, `close_connection`, `server`, `request` | the same | attributes; `headers` is an `HTTPMessage`; the first four and `close_connection` may be assigned, as in `self.path = "/index.html"` before `super().do_GET()` |
| `self.rfile.read(n)`, `self.wfile.write(b)` | the same | `rfile` and `wfile` are binary `File`s |
| `send_response(code, message)`, `send_response_only`, `send_header(k, v)`, `end_headers()`, `flush_headers()`, `send_error(code, message, explain)` | the same | none; a header value is a `str` or an `int` |
| `log_message(format, *args)`, `log_request`, `log_error`, `version_string`, `date_time_string`, `log_date_time_string`, `address_string`, `handle_expect_100` | the same | Python's |
| `setup()`, `handle()`, `handle_one_request()`, `parse_request()`, `finish()` | the same | the steps of a request, Python's. An override of any method of a handler or a server is the one that runs ([ADR 316](doc/adr/0316-a-request-handler-s-overrides-are-the-ones-the-server-calls.md)) |
| `server_version = "X/1"`, `protocol_version`, `sys_version`, `error_message_format`, `error_content_type`, `default_request_version`, `responses` | the same, in the class body | read off the program's class |
| `SimpleHTTPRequestHandler`, `partial(SimpleHTTPRequestHandler, directory=d)` | `Http.server.SimpleHTTPRequestHandler`, a subclass with `directory = d` | serves the files under `directory`, with the headers `extra_response_headers` lists, a class attribute too; `send_head`, `list_directory`, `translate_path`, `copyfile` and `guess_type`, and `index_pages`, `extensions_map` and `default_content_type` in the class body |
| `HTTPSServer(server_address, RequestHandlerClass, bind_and_activate=True, *, certfile, keyfile=None, password=None, alpn_protocols=None)`, `ThreadingHTTPSServer(...)` | `Http.server.HTTPSServer(...)`, with the same parameters | a server over TLS; `certfile` is required |

A wrong kind of argument is refused in POOP's words: `Http.server.HTTPServer(("127.0.0.1", 0), 1)` answers `#HTTPServer's RequestHandlerClass must be a subclass of BaseRequestHandler, got an int`. An address in use raises `OSError`, as in Python.

### `Cmath`

Python's `cmath` module, as a class with no instances ([ADR 148](doc/adr/0148-cmath-is-an-injected-class-mirroring-the-cmath-module.md)). Nothing is added to `complex`, since Python's has no `sqrt` or `phase` of its own.

| Python | POOP | Answers |
|---|---|---|
| `cmath.pi`, `e`, `tau`, `inf`, `nan` | `Cmath.pi`, and so on | a `float` |
| `cmath.infj`, `nanj` | `Cmath.infj`, `Cmath.nanj` | a `complex` |
| `cmath.sqrt(z)`, `exp`, `log(z[, base])`, `log10`, the six trigonometric and six hyperbolic functions | the same, on `Cmath` | a `complex` |
| `cmath.phase(z)` | `Cmath.phase(z)` | a `float` |
| `cmath.polar(z)` | `Cmath.polar(z)` | a `tuple` of two `float`s |
| `cmath.rect(r, phi)` | `Cmath.rect(r, phi)` | a `complex` |
| `cmath.isfinite(z)`, `isinf`, `isnan`, `isclose(a, b, *, rel_tol, abs_tol)` | the same, on `Cmath` | a `bool` |

A number is an `int`, a `float`, a `bool`, a `complex`, a `Decimal` or a `Fraction` ([ADR 314](doc/adr/0314-cmath-and-colorsys-take-a-decimal-and-a-fraction.md)); `rect`'s two and `isclose`'s tolerances are real. Another kind is refused in POOP's words: `Cmath.sqrt("x")` answers `#sqrt expects a number, got a str`. A value outside a function's domain keeps `cmath`'s sentence: `Cmath.log(0)` is `ValueError: math domain error`.

### `Copy`

Python's `copy` module, as a class with no instances ([ADR 147](doc/adr/0147-copy-is-an-injected-class-mirroring-the-copy-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `copy.copy(x)` | `Copy.copy(x)` | a new object of `x`'s class, with a storage of its own over the same items and attributes ([ADR 335](doc/adr/0335-a-copy-holds-a-storage-of-its-own.md)); a value that cannot change, a `tuple` or a block, answers itself |
| `copy.deepcopy(x)` | `Copy.deepcopy(x)` | a new object of `x`'s class holding copies of what `x` holds |
| `copy.replace(obj, **changes)` | `Copy.replace(obj, **changes)` | a copy of a dataclass instance, a named tuple, a `Date`, a `Time` or a `DateTime` with the fields named changed |
| `copy.Error` | `Copy.Error` | the class of `copy`'s own failures |

`Copy.deepcopy(x, memo)` takes the memo a `__deepcopy__` was handed, a `dict`, and passes it on. `__copy__`, `__deepcopy__`, `__getstate__`, `__setstate__`, `__reduce__` and `__reduce_ex__` are called as Python calls them and handed POOP values ([ADR 307](doc/adr/0307-a-program-s-copy-and-template-hooks-are-handed-poop-values.md)). What `copy` cannot rebuild, a `File` on the disk, a lock, one of `Itertools`'s, is refused in POOP's words: `Copy.copy(f)` answers `#copy cannot copy a File`. `Copy.replace(5)` answers `#replace cannot copy an int`, and a field a dataclass does not have, `#replace has no field 'z' to change on a Point`.

### `Binascii`

Python's `binascii` module, as a class with no instances ([ADR 149](doc/adr/0149-binascii-is-an-injected-class-mirroring-the-binascii-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `binascii.hexlify(data, sep, bytes_per_sep)`, `b2a_hex` | `Binascii.hexlify(...)`, `Binascii.b2a_hex(...)` | a `bytes` of hexadecimal digits |
| `binascii.unhexlify(hexstr, *, ignorechars)`, `a2b_hex` | `Binascii.unhexlify(...)`, `Binascii.a2b_hex(...)` | a `bytes` |
| `binascii.b2a_base64`, `b2a_base32`, `b2a_base85`, `b2a_ascii85`, `b2a_uu`, `b2a_qp` | the same, on `Binascii`, with the same keywords | a `bytes` of encoded text |
| `binascii.a2b_base64`, `a2b_base32`, `a2b_base85`, `a2b_ascii85`, `a2b_uu`, `a2b_qp` | the same, on `Binascii`, with the same keywords | a `bytes` |
| `binascii.crc32(data, crc=0)`, `crc_hqx(data, crc)` | `Binascii.crc32(...)`, `Binascii.crc_hqx(...)` | an `int` |
| `binascii.BASE64_ALPHABET` and the nine other alphabets | `Binascii.BASE64_ALPHABET`, and so on | a `bytes` |
| `binascii.Error`, `binascii.Incomplete` | `Binascii.Error`, `Binascii.Incomplete` | the classes of `binascii`'s failures; `Error` is a `ValueError` |

Data is a buffer; a decoder also takes an ASCII `str`, as Python's does. A flag is a `bool` or an `int`, as Python's is. Another kind is refused in POOP's words: `Binascii.hexlify(5)` answers `#hexlify's data must be a bytes-like object, got an int`, and `Binascii.b2a_base64(b"x", padded="yes")` answers `#b2a_base64's padded must be a bool, got a str`. A malformed encoding keeps `binascii`'s sentence: `Binascii.unhexlify("zz")` is `Error: Non-hexadecimal digit found`.

### `Mimetypes`

Python's `mimetypes` module, as a class with no instances ([ADR 150](doc/adr/0150-mimetypes-is-an-injected-class-mirroring-the-mimetypes-module.md)). Its functions read and change the one table the module keeps.

| Python | POOP | Answers |
|---|---|---|
| `mimetypes.guess_type(url, strict=True)` | `Mimetypes.guess_type(url, strict=True)` | a `tuple` of the type and the encoding, each a `str` or `None` |
| `mimetypes.guess_file_type(path, *, strict=True)` | `Mimetypes.guess_file_type(path, strict=True)` | the same `tuple` |
| `mimetypes.guess_extension(type, strict=True)` | `Mimetypes.guess_extension(type, strict=True)` | a `str`, or `None` |
| `mimetypes.guess_all_extensions(type, strict=True)` | `Mimetypes.guess_all_extensions(type, strict=True)` | a `list` of `str`s |
| `mimetypes.add_type(type, ext, strict=True)` | `Mimetypes.add_type(type, ext, strict=True)` | `None`; the table learns the pair |
| `mimetypes.init(files=None)` | `Mimetypes.init(files=None)` | `None`; the table is rebuilt from the files named, or from the system's |
| `mimetypes.read_mime_types(file)` | `Mimetypes.read_mime_types(file)` | a `dict` of extensions to types, or `None` when the file cannot be read |

A name or a file is a `str` or a `Path`, and `strict` a `bool`. Another kind is refused in POOP's words: `Mimetypes.guess_type(5)` answers `#guess_type expects a str or a path, got an int`. The `MimeTypes` class, a table of a program's own, and the module's `types_map`, `common_types`, `encodings_map`, `suffix_map`, `knownfiles` and `inited` have no POOP form.

### `Bz2`

Python's `bz2` module, as a class with no instances ([ADR 151](doc/adr/0151-bz2-is-an-injected-class-mirroring-the-bz2-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `bz2.compress(data, compresslevel=9)` | `Bz2.compress(data, compresslevel=9)` | a `bytes` |
| `bz2.decompress(data)` | `Bz2.decompress(data)` | a `bytes` |
| `bz2.open(filename, mode="rb", compresslevel=9, encoding, errors, newline)` | `Bz2.open(...)`, with the same parameters | a `File`, binary unless `mode` holds `t` |
| `bz2.BZ2Compressor(compresslevel=9)` | `Bz2.BZ2Compressor(compresslevel=9)` | a `BZ2Compressor`, answering `compress(data)` and `flush()` |
| `bz2.BZ2Decompressor()` | `Bz2.BZ2Decompressor()` | a `BZ2Decompressor`, answering `decompress(data, max_length=-1)` and the attributes `eof`, `unused_data` and `needs_input` |

`filename` is a `str`, a `Path` or a `File` already open; the file is read and written with no sandbox, as `Path`'s are. `BZ2File` has no POOP form of its own: `open` answers its instances as a `File`. A wrong kind is refused in POOP's words: `Bz2.compress("x")` answers `#compress expects bytes, got a str`. A stream `bz2` cannot read keeps its sentence: `Bz2.decompress(b"hello")` is `OSError: Invalid data stream`.

### `Lzma`

Python's `lzma` module, as a class with no instances ([ADR 152](doc/adr/0152-lzma-is-an-injected-class-mirroring-the-lzma-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `lzma.compress(data, format, check, preset, filters)` | `Lzma.compress(...)`, with the same parameters | a `bytes` |
| `lzma.decompress(data, format, memlimit, filters)` | `Lzma.decompress(...)`, with the same parameters | a `bytes` |
| `lzma.open(filename, mode="rb", *, format, check, preset, filters, encoding, errors, newline)` | `Lzma.open(...)`, with the same parameters | a `File`, binary unless `mode` holds `t` |
| `lzma.is_check_supported(check_id)` | `Lzma.is_check_supported(check_id)` | a `bool` |
| `lzma.LZMACompressor(format, check, preset, filters)` | `Lzma.LZMACompressor(...)` | an `LZMACompressor`, answering `compress(data)` and `flush()` |
| `lzma.LZMADecompressor(format, memlimit, filters)` | `Lzma.LZMADecompressor(...)` | an `LZMADecompressor`, answering `decompress(data, max_length=-1)` and the attributes `check`, `eof`, `unused_data` and `needs_input` |
| `lzma.FORMAT_XZ`, `CHECK_SHA256`, `FILTER_LZMA2`, `PRESET_EXTREME` and the other constants | `Lzma.FORMAT_XZ`, and so on | an `int` |
| `lzma.LZMAError` | `Lzma.LZMAError` | the class of `lzma`'s failures, an `Exception` |

A filter chain is a `list` of `dict`s with `str` keys and `int` values, as in Python: `[{"id": Lzma.FILTER_LZMA2, "preset": 6}]`. `filename` is a `str`, a `Path` or a `File` already open; the file is read and written with no sandbox, as `Path`'s are. `LZMAFile` has no POOP form of its own: `open` answers its instances as a `File`. A wrong kind is refused in POOP's words: `Lzma.compress(b"x", filters=[5])` answers `#compress's filters must hold dicts, got an int`. A stream `lzma` cannot read keeps its sentence: `Lzma.decompress(b"nope!nope!nope!")` is `LZMAError: Input format not supported by decoder`.

### `Tempfile`

Python's `tempfile` module, as a class with no instances ([ADR 153](doc/adr/0153-tempfile-is-an-injected-class-mirroring-the-tempfile-module.md), [ADR 218](doc/adr/0218-tempfile-mkstemp-answers-a-descriptor-and-a-path.md)).

| Python | POOP | Answers |
|---|---|---|
| `tempfile.TemporaryFile(mode="w+b", buffering, encoding, newline, suffix, prefix, dir, *, errors)` | `Tempfile.TemporaryFile(...)`, with the same parameters | a `File`, removed when closed |
| `tempfile.NamedTemporaryFile(..., delete=True, *, errors, delete_on_close=True)` | `Tempfile.NamedTemporaryFile(...)` | a `File` whose `name` is a path on the disk |
| `tempfile.SpooledTemporaryFile(max_size=0, ...)` | `Tempfile.SpooledTemporaryFile(...)` | a `File` kept in memory until it grows past `max_size` or is sent `rollover` |
| `tempfile.TemporaryDirectory(suffix, prefix, dir, ignore_cleanup_errors, *, delete)` | `Tempfile.TemporaryDirectory(...)` | a `TemporaryDirectory`, with the attribute `name` and the message `cleanup()`; `With` hands its body the name and removes the directory |
| `tempfile.mkstemp(suffix, prefix, dir, text=False)` | `Tempfile.mkstemp(...)` | a `tuple` of the new file's open descriptor, an `int`, and its path, a `str` |
| `tempfile.mkdtemp(suffix, prefix, dir)` | `Tempfile.mkdtemp(...)` | a `str`, the name of a new directory the program removes itself |
| `tempfile.mktemp(suffix="", prefix="tmp", dir)` | `Tempfile.mktemp(...)` | a `str`, a name no file has yet |
| `tempfile.gettempdir()`, `gettempdirb()`, `gettempprefix()`, `gettempprefixb()` | the same, on `Tempfile` | a `str` or a `bytes` |
| `tempfile.TMP_MAX` | `Tempfile.TMP_MAX` | an `int` |

`dir` is a `str` or a `Path`, and a flag a `bool`. Another kind is refused in POOP's words: `Tempfile.mkdtemp(dir=5)` answers `#mkdtemp's dir must be a str or a path, got an int`. A failure on the disk is worded as `Path`'s are. The descriptor `mkstemp` answers stays open until it is closed, as in Python; no message of `Os` reads, writes or closes a descriptor yet, so a program reaches the file through its path. `tempdir`, the module's setting `gettempdir` reads, has no POOP form.

### `Shutil`

Python's `shutil` module, as a class with no instances ([ADR 154](doc/adr/0154-shutil-is-an-injected-class-mirroring-the-shutil-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `shutil.copy(src, dst, *, follow_symlinks=True)`, `copy2`, `copyfile` | the same, on `Shutil` | the destination, a `str` or a `Path` as it was given |
| `shutil.copymode(src, dst)`, `copystat` | the same, on `Shutil` | `None` |
| `shutil.copyfileobj(fsrc, fdst, length=0)` | `Shutil.copyfileobj(fsrc, fdst, length=0)` | `None`; `fsrc` and `fdst` are `File`s |
| `shutil.copytree(src, dst, symlinks, ignore, copy_function, ignore_dangling_symlinks, dirs_exist_ok)` | `Shutil.copytree(...)`, with the same parameters | the destination |
| `shutil.ignore_patterns(*patterns)` | `Shutil.ignore_patterns(*patterns)` | a block over a directory and its names, answering the `set` of names to leave out |
| `shutil.move(src, dst, copy_function=copy2)` | `Shutil.move(...)` | the destination |
| `shutil.rmtree(path, ignore_errors=False, *, dir_fd=None)` | `Shutil.rmtree(path, ignore_errors=False, dir_fd=None)` | `None` |
| `shutil.make_archive(base_name, format, root_dir, base_dir, verbose, dry_run, owner, group)` | `Shutil.make_archive(...)` | a `str`, the archive's name |
| `shutil.unpack_archive(filename, extract_dir, format, *, filter)` | `Shutil.unpack_archive(...)` | `None`; `Shutil.ReadError` for what is no archive |
| `shutil.get_archive_formats()`, `get_unpack_formats()` | the same, on `Shutil` | a `list` of `tuple`s |
| `shutil.which(cmd, mode, path)` | `Shutil.which(...)` | a `str`, or `None` |
| `shutil.chown(path, user, group, *, dir_fd=None, follow_symlinks=True)` | `Shutil.chown(...)` | `None` |
| `shutil.disk_usage(path)` | `Shutil.disk_usage(path)` | a named tuple with `total`, `used` and `free` |
| `shutil.get_terminal_size(fallback=(80, 24))` | `Shutil.get_terminal_size(...)` | a named tuple with `columns` and `lines` |
| `shutil.Error`, `SameFileError`, `SpecialFileError` | `Shutil.Error`, and so on | the classes of `shutil`'s failures, each an `OSError` |

A path is a `str` or a `Path`, and a copy, a move, `rmtree`, `chown`, `which` and `disk_usage` take a `bytes` path as well, answering `bytes` for one, as `Shutil.copy(b"a.txt", b"b.txt")` answers `b'b.txt'`; the disk is reached with no sandbox, as `Path` reaches it. `ignore` is a block over a directory and the `list` of its names, answering a collection of the names to leave out; `copy_function` is a block over a source and a destination. A wrong kind is refused in POOP's words: `Shutil.copy(5, "x")` answers `#copy expects a str, a bytes or a path, got an int`. A failure on the disk is worded as `Path`'s are, and `shutil`'s own keep their sentences: `Shutil.copy("a.txt", "a.txt")` is `SameFileError: 'a.txt' and 'a.txt' are the same file`. `rmtree`'s `onerror` and `onexc`, `make_archive`'s `logger` and the four functions that register and unregister archive formats have no POOP form.

### `Zipfile`

Python's `zipfile` module, as a class with no instances ([ADR 155](doc/adr/0155-zipfile-is-an-injected-class-mirroring-the-zipfile-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `zipfile.ZipFile(file, mode="r", compression, allowZip64, compresslevel, *, strict_timestamps, metadata_encoding)` | `Zipfile.ZipFile(...)`, with the same parameters | a `ZipFile`; `With` closes it |
| `z.namelist()`, `z.infolist()`, `z.getinfo(name)` | the same | a `list` of `str`s, a `list` of `ZipInfo`s, a `ZipInfo` |
| `z.read(name, pwd)`, `z.open(name, mode, pwd, *, force_zip64)` | the same | a `bytes`; a binary `File` |
| `z.write(filename, arcname, compress_type, compresslevel)`, `z.writestr(zinfo_or_arcname, data, ...)`, `z.mkdir(name, mode)` | the same | `None` |
| `z.extract(member, path, pwd)`, `z.extractall(path, members, pwd)` | the same | the path written, a `str`; `None` |
| `z.testzip()`, `z.printdir(file)`, `z.setpassword(pwd)`, `z.close()` | the same | the first bad member's name or `None`; `None` |
| `z.comment`, `z.filename`, `z.mode` | the same; `comment` is assigned as Python's is | a `bytes`; a `str` |
| `zipfile.ZipInfo(filename, date_time)`, `ZipInfo.from_file(filename, arcname)` | `Zipfile.ZipInfo(...)`, `Zipfile.ZipInfo.from_file(...)` | a `ZipInfo`, whose `filename`, `date_time`, `file_size`, `compress_size`, `CRC`, `compress_type` and other fields are attributes, read and assigned as Python's are, and which answers `is_dir()` |
| `zipfile.Path(root, at="")`, `p / "docs"`, `p.joinpath(*names)`, `p.iterdir()`, `p.glob(pattern)`, `p.rglob(pattern)` | `Zipfile.Path(root, at="")`, and the same | a `Path` over the archive's members; an iterator of them ([ADR 346](doc/adr/0346-zipfile-holds-path.md)) |
| `p.read_text()`, `p.read_bytes()`, `p.open(mode, encoding, errors, newline, pwd=…)`, `p.exists()`, `p.is_dir()`, `p.is_file()`, `p.is_symlink()`, `p.match(pattern)`, `p.relative_to(other)` | the same | a `str`; a `bytes`; a `File`; a `bool`; a `str` |
| `p.name`, `p.stem`, `p.suffix`, `p.suffixes`, `p.parent`, `p.filename`, `p.root`, `p.at` | the same, attributes | `filename` is a path on the disk |
| `zipfile.is_zipfile(filename)` | `Zipfile.is_zipfile(filename)` | a `bool` |
| `zipfile.ZIP_STORED`, `ZIP_DEFLATED`, `ZIP_BZIP2`, `ZIP_LZMA`, `ZIP_ZSTANDARD` | `Zipfile.ZIP_STORED`, and so on | an `int` |
| `zipfile.BadZipFile` (`BadZipfile`, `error`), `LargeZipFile` | `Zipfile.BadZipFile`, and so on | the classes of `zipfile`'s failures |

An archive is a `str`, a `Path` or a `File` already open; a member is named by a `str` or a `ZipInfo`; a password is a `bytes`. The disk is reached with no sandbox, as `Path` reaches it. A wrong kind is refused in POOP's words: `Zipfile.ZipFile(5)` answers `#ZipFile expects a str, a path or a file, got an int`. `zipfile`'s own failures keep their sentences: `Zipfile.ZipFile("a.txt")` is `BadZipFile: File is not a zip file`, and a missing member is `KeyError: There is no item named 'nope' in the archive`. `PyZipFile`, which compiles Python modules, has no POOP form.

### `Tarfile`

Python's `tarfile` module, as a class with no instances ([ADR 156](doc/adr/0156-tarfile-is-an-injected-class-mirroring-the-tarfile-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `tarfile.open(name, mode="r", fileobj, bufsize, *, format, dereference, ignore_zeros, encoding, errors, compresslevel, preset)` | `Tarfile.open(...)`, with the same parameters; also `Tarfile.TarFile.open(...)` | a `TarFile`; `With` closes it |
| `tarfile.TarFile(name, mode, fileobj, ...)` | `Tarfile.TarFile(...)`, with modes `"r"`, `"a"`, `"w"` and `"x"` | a `TarFile` over an uncompressed archive |
| `t.getmember(name)`, `t.getmembers()`, `t.getnames()`, `t.next()` | the same | a `TarInfo`, a `list` of them, a `list` of `str`s, the next `TarInfo` or `None` |
| `t.extractfile(member)` | the same | a binary `File`, or `None` for a member that is not a file |
| `t.extract(member, path, set_attrs, *, numeric_owner, filter)`, `t.extractall(path, members, *, numeric_owner, filter)` | the same; `filter` is a filter's name, such as `"data"`, or a block over a `TarInfo` and a path | `None` |
| `t.add(name, arcname, recursive, *, filter)`, `t.addfile(tarinfo, fileobj)`, `t.gettarinfo(name, arcname, fileobj)` | the same; `filter` is a block over a `TarInfo` that answers it or `None` | `None`; `None`; a `TarInfo` |
| `t.list(verbose, *, members)`, `t.close()`, `t.name`, `t.mode` | the same | `None`; `None`; a `str`; a `str` |
| `t.format`, `t.encoding`, `t.errors`, `t.dereference`, `t.ignore_zeros`, `t.debug`, `t.errorlevel`, `t.extraction_filter`, `t.pax_headers` | the same, on the archive or in the body of a subclass | settings, read and assigned; `pax_headers` is a live `dict` |
| `tarfile.TarInfo(name)` | `Tarfile.TarInfo(name)` | a `TarInfo`, whose `name`, `size`, `mtime`, `mode`, `type`, `linkname`, `uid`, `gid`, `uname`, `gname` and other fields are read and assigned as Python's are; it answers `replace(...)`, `get_info()`, `tobuf(...)` and the `is*` messages, and `TarInfo.frombuf(buf, encoding, errors)` reads one |
| `tarfile.fully_trusted_filter`, `tar_filter`, `data_filter` | `Tarfile.data_filter(member, path)`, and so on | a `TarInfo` |
| `tarfile.is_tarfile(name)` | `Tarfile.is_tarfile(name)` | a `bool` |
| `tarfile.ENCODING`, `USTAR_FORMAT`, `GNU_FORMAT`, `PAX_FORMAT`, `DEFAULT_FORMAT` | `Tarfile.ENCODING`, and so on | a `str`; an `int` |
| `tarfile.TarError` and its subclasses, `FilterError` and its six | `Tarfile.TarError`, and so on | the classes of `tarfile`'s failures; a filter's holds the member it refused as `tarinfo` |

An archive is a `str` or a `Path`, or a `File` already open passed as `fileobj`. The disk is reached with no sandbox, as `Path` reaches it. A wrong kind is refused in POOP's words: `Tarfile.open(fileobj=5)` answers `#open expects a str, a path or a file, got an int`. `tarfile`'s own failures keep their sentences: `Tarfile.open("x.tar", "w:nope")` is `CompressionError: unknown compression type 'nope'`. `Tarfile.TarFile` refuses a compressed mode, which `Tarfile.open` takes. A `ZipInfo`'s fields and a `ZipFile`'s `comment` are assigned as Python's are, from the same ADR.

### `Configparser`

Python's `configparser` module, as a class with no instances ([ADR 157](doc/adr/0157-configparser-is-an-injected-class-mirroring-the-configparser-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `configparser.ConfigParser(defaults, allow_no_value, *, delimiters, comment_prefixes, inline_comment_prefixes, strict, empty_lines_in_values, default_section, interpolation, allow_unnamed_section)` | `Configparser.ConfigParser(...)`, with the same parameters; also `RawConfigParser` | a parser |
| `c.read(filenames, encoding)`, `c.read_file(f, source)`, `c.read_string(string, source)`, `c.read_dict(dictionary, source)` | the same; `filenames` is a `str`, a `Path` or a `list` of them, `f` a `File` opened as text | a `list` of the names read; `None` |
| `c.sections()`, `c.options(section)`, `c.defaults()`, `c.has_section(section)`, `c.has_option(section, option)` | the same | a `list` of `str`s, a `Dict`, a `bool` |
| `c.get(section, option, *, raw, vars, fallback)`, `getint`, `getfloat`, `getboolean` | the same | a `str` (or `None` for an option with no value), an `int`, a `float`, a `bool`; the `fallback` as passed |
| `c.items(section, raw, vars)`, `c.items()` | the same | a `list` of `(name, value)` tuples; of `(name, SectionProxy)` tuples |
| `c.add_section(section)`, `c.set(section, option, value)`, `c.remove_option(...)`, `c.remove_section(...)` | the same | `None`; a `bool` for the removals |
| `c.write(fileobject, space_around_delimiters)` | the same, to a `File` opened as text | `None` |
| `c.pop(section, default)`, `popitem()`, `setdefault(section, options)`, `update({...})`, `clear()`, `c == other`, `c.default_section` | the same, on a section too | as a `dict`'s |
| `c["db"]`, `c["db"] = {...}`, `"db" in c`, `list(c)`, `len(c)` | `c.at("db")`, `c.at_put("db", {...})`, `c.includes("db")`, `list(c)`, `c.len()`; walked by its sections, as in `c.do(lambda section: …)` | a `SectionProxy`, and so on |
| `c.optionxform = str`, `c.BOOLEAN_STATES = {...}`, `c.SECTCRE = re.compile(...)` | `c.optionxform = lambda option: option`, `c.BOOLEAN_STATES = {...}`, `c.SECTCRE = Re.compile(...)` | the last two in a subclass's body too |
| `s["port"]`, `s["port"] = "1"`, `s.get(option, fallback, *, raw, vars)`, `s.getint(...)`, `s.name`, `s.parser` | `s.at("port")`, `s.at_put("port", "1")`, the same messages, and `includes`, `keys`, `values`, `items`, `len`; walked by its options | |
| `configparser.Interpolation()`, `BasicInterpolation()`, `ExtendedInterpolation()` | `Configparser.BasicInterpolation()`, and so on | a parser's `interpolation`; `None` interpolates nothing |
| `configparser.DEFAULTSECT`, `MAX_INTERPOLATION_DEPTH`, `UNNAMED_SECTION` | `Configparser.DEFAULTSECT`, and so on | a `str`, an `int`, the marker of the section before the first header |
| `configparser.Error` and its subclasses | `Configparser.Error`, `Configparser.NoSectionError`, and so on | the classes of `configparser`'s failures, built from the section, the option or the line and answering each as an attribute, as Python's are ([ADR 318](doc/adr/0318-an-exception-python-builds-from-its-parts-is-built-from-them.md)) |

Files are read and written with no sandbox, as `Path` reaches them. A wrong kind is refused in POOP's words: `c.set("db", "port", 5)` answers `#set's value must be a str, got an int`. `configparser`'s own failures keep their sentences: `c.get("nope", "x")` is `NoSectionError: No section: 'nope'`, and a value that is no number is `#getint cannot read 'abc' as an int`. `converters`, which adds a `get` message per converter, and `ConverterMapping` have no POOP form, nor have the hooks a Python subclass of `Interpolation` overrides, or `dict_type`.

### `Contextlib`

Python's `contextlib` module, as a class with no instances ([ADR 158](doc/adr/0158-contextlib-is-an-injected-class-mirroring-part-of-the-contextlib-module.md)). Each manager is entered with `With`.

| Python | POOP | The body is handed |
|---|---|---|
| `with suppress(*exceptions):` | `With(lambda: Contextlib.suppress(KeyError)).do(...)` | `None`; a failure of a class named is dropped, and `do` answers `None` |
| `with closing(thing) as t:` | `With(lambda: Contextlib.closing(thing)).do(lambda t: ...)` | `thing`, sent `close` when the body ends |
| `with nullcontext(enter_result) as v:` | `With(lambda: Contextlib.nullcontext(5)).do(lambda v: ...)` | `enter_result`, or `None` |
| `with chdir(path):` | `With(lambda: Contextlib.chdir("sub")).do(...)` | `None`; `path` is a `str` or a `Path` |
| `with redirect_stdout(f):`, `with redirect_stderr(f):` | `With(lambda: Contextlib.redirect_stdout(f)).do(...)` | `f`, a `File` opened as text, or `None`, which drops what is printed |
| `@contextmanager` over a function that yields once; `with f(x) as v:` | `@Contextlib.contextmanager` over a method or block that yields once; `With(lambda: obj.f(x)).do(lambda v: ...)` ([ADR 265](doc/adr/0265-contextlib-contextmanager-turns-a-generator-into-a-manager.md)) | what it yields; the rest of its body runs when the body ends |
| `@asynccontextmanager` over an async function that yields once; `async with f(x) as v:` | `@Contextlib.asynccontextmanager` over an async method that yields once; `AsyncWith(lambda: obj.f(x)).do(lambda v: self.body(v))` ([ADR 268](doc/adr/0268-contextlib-asynccontextmanager-and-aclosing-are-entered-with-asyncwith.md)) | what it yields; the rest of its body runs when the body ends |
| `async with aclosing(agen) as g:` | `AsyncWith(lambda: Contextlib.aclosing(agen)).do(lambda g: self.body(g))` | `agen`, whose `aclose()` is awaited when the body ends |
| `with ExitStack() as stack:` | `With(lambda: Contextlib.ExitStack()).do(lambda stack: ...)` | the stack |
| `stack.enter_context(cm)`, `stack.push(exit)`, `stack.callback(fn, *args, **kwds)`, `stack.pop_all()`, `stack.close()` | the same; `push` takes a manager or a block over `kind, error, trace`, which answers whether the failure is dropped | what `cm`'s entry answers; `exit`; `fn`; a new `ExitStack`; `None` |
| `async with AsyncExitStack() as stack:` | `AsyncWith(lambda: Contextlib.AsyncExitStack()).do(lambda stack: self.body(stack))` ([ADR 170](doc/adr/0170-contextlib-async-exit-stack-is-entered-with-asyncwith.md)) | the stack, which also answers `ExitStack`'s messages |
| `await stack.enter_async_context(cm)`, `stack.push_async_exit(exit)`, `stack.push_async_callback(fn, *args, **kwds)`, `await stack.aclose()` | `stack.enter_async_context(cm).await_()`, `stack.push_async_exit(exit)`, `stack.push_async_callback(self.fn, ...)`, `stack.aclose().await_()`; a pushed block answers a coroutine | what `cm`'s entry answers; `exit`; `fn`; `None` |

A pushed block is handed what `Try` hands a handler: the failure's class, the error, and `None` for the trace, or three `None`s when the body succeeded. A wrong kind is refused in POOP's words: `Contextlib.suppress(5)` answers `#suppress expects exception classes, got an int`. `ContextDecorator` is not mirrored, and `AbstractContextManager` and `AbstractAsyncContextManager` have no POOP form either. `Contextlib.aclosing(5)` is refused as `#aclosing expects something that understands #aclose, such as an async generator, got an int`. A block an `AsyncExitStack` unwinds must answer a coroutine, or it is refused as `#push_async_callback's block answered an int, which cannot be awaited — hand it an async method`.

### `Io`

Python's `io` module, as a class with no instances ([ADR 159](doc/adr/0159-io-is-an-injected-class-mirroring-part-of-the-io-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `io.StringIO(initial_value, newline)` | `Io.StringIO(...)`, with the same parameters | a `File` of text kept in memory; a subclass's own `write`, `read`, `readline`, `flush` or `close` is the one `print(file=...)`, `Csv`, `Json` and the rest use ([ADR 317](doc/adr/0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md)) |
| `io.BytesIO(initial_bytes)` | `Io.BytesIO(...)` | a `File` of bytes kept in memory |
| `s.getvalue()` | the same | a `str` |
| `b.getvalue()`, `b.getbuffer()` | the same | a `bytes`, a `memoryview` |
| `f.buffer`, `f.errors`, `f.newlines`, `f.line_buffering`, `f.write_through`, on a file of text | the same ([ADR 356](doc/adr/0356-a-file-answers-every-message-of-python-s-files.md)) | the `File` of bytes under it; a `str`; `None`, a `str` or a `tuple`; a `bool`; a `bool` |
| `sys.stdout.reconfigure(encoding=None, errors=None, newline, line_buffering=None, write_through=None)`, on any file of text | `Sys.stdout.reconfigure(...)`, the same | none |
| `f.peek(size)`, `f.read1(size)`, `f.raw`, on a file of bytes; `f.readall()`, `f.closefd`, on one opened with `buffering=0` | the same | a `bytes`, a `bytes`, the `File` with no buffer under it; a `bytes`, a `bool` |
| `f.detach()` | the same | the file under it: what `Io.TextIOWrapper` was given, or a `File` |
| `f.readinto(buffer)`, `f.readinto1(buffer)`, on any binary file | the same; `buffer` a `bytearray`, an `Array` or a writable `memoryview` | how many bytes it wrote there |
| `io.TextIOWrapper(buffer, encoding, errors, newline, line_buffering, write_through)` | `Io.TextIOWrapper(...)`, `buffer` a `File` opened as bytes | a `File` opened as text |
| `io.text_encoding(encoding, stacklevel)` | `Io.text_encoding(...)` | a `str` |
| `io.SEEK_SET`, `SEEK_CUR`, `SEEK_END`, `DEFAULT_BUFFER_SIZE` | `Io.SEEK_SET`, and so on | an `int` |
| `io.UnsupportedOperation`, `BlockingIOError` | `Io.UnsupportedOperation`, `Io.BlockingIOError` | the classes of the failures, both under `OSError` |

A stream in memory answers every message a `File` does, and goes wherever a `File` goes: `Csv.writer`, `Contextlib.redirect_stdout`, `Configparser`'s `write`. A message Python's file of that kind lacks is refused: `File does not understand #peek — Python's file of this kind does not answer it`. Reading a file opened only to write is `UnsupportedOperation: not readable`, which `OSError` also catches; Python's also derives from `ValueError`, which POOP's does not. `open`, `open_code`, `FileIO`, `BufferedReader`, `BufferedWriter`, `BufferedRWPair` and `BufferedRandom` open a file by its name, which only `Path` does; `IOBase`, `RawIOBase`, `BufferedIOBase`, `TextIOBase`, `Reader`, `Writer` and `IncrementalNewlineDecoder` are what a Python class builds on.

### `Filecmp`

Python's `filecmp` module, as a class with no instances ([ADR 160](doc/adr/0160-filecmp-is-an-injected-class-mirroring-the-filecmp-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `filecmp.cmp(f1, f2, shallow)` | `Filecmp.cmp(...)`; `f1` and `f2` are a `str` or a `Path` | a `bool` |
| `filecmp.cmpfiles(a, b, common, shallow)` | `Filecmp.cmpfiles(...)`; `common` a collection of `str`s | a `tuple` of three `list`s: match, mismatch, errors |
| `filecmp.dircmp(a, b, ignore, hide, *, shallow)` | `Filecmp.dircmp(...)` | a `dircmp` |
| `d.left`, `d.right`, `d.ignore`, `d.hide`, `d.left_list`, `d.right_list`, `d.common`, `d.left_only`, `d.right_only`, `d.common_dirs`, `d.common_files`, `d.common_funny`, `d.same_files`, `d.diff_files`, `d.funny_files`, `d.subdirs` | the same, as attributes | a side as given; `list`s of `str`s; a `Dict` of names to `dircmp`s |
| `d.report()`, `d.report_partial_closure()`, `d.report_full_closure()` | the same | `None`, after printing |
| `filecmp.clear_cache()`, `filecmp.DEFAULT_IGNORES` | `Filecmp.clear_cache()`, `Filecmp.DEFAULT_IGNORES` | `None`; a `list` of `str`s |

The disk is reached with no sandbox, as `Path` reaches it, and a missing file is `FileNotFoundError: No such file or directory: 'nope'`. A wrong kind is refused in POOP's words: `Filecmp.cmp(5, "a")` answers `#cmp expects a str or a path, got an int`.

### `Quopri`

Python's `quopri` module, as a class with no instances ([ADR 161](doc/adr/0161-quopri-is-an-injected-class-mirroring-the-quopri-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `quopri.encodestring(s, quotetabs, header)`, `quopri.decodestring(s, header)` | `Quopri.encodestring(...)`, `Quopri.decodestring(...)`; `s` a buffer | a `bytes` |
| `quopri.encode(input, output, quotetabs, header)`, `quopri.decode(input, output, header)` | `Quopri.encode(...)`, `Quopri.decode(...)`; `input` and `output` `File`s opened as bytes | `None` |

A wrong kind is refused in POOP's words: `Quopri.encodestring("a")` answers `#encodestring's s must be a bytes-like object, got a str`, and `Quopri.encode(5, out, False)` answers `#encode's input must be a file opened as bytes, got an int`.

### `Reprlib`

Python's `reprlib` module, as a class with no instances ([ADR 162](doc/adr/0162-reprlib-is-an-injected-class-mirroring-part-of-the-reprlib-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `reprlib.repr(x)` | `Reprlib.repr(x)` | a `str`, shortened as Python shortens `x`'s twin |
| `reprlib.Repr(*, maxlevel, maxtuple, maxlist, maxarray, maxdict, maxset, maxfrozenset, maxdeque, maxstring, maxlong, maxother, fillvalue, indent)` | `Reprlib.Repr(...)`, with the same keywords | a `Repr` |
| `r.repr(x)`, `r.repr1(x, level)` | the same | a `str` |
| `reprlib.aRepr` | `Reprlib.aRepr` | the `Repr` whose limits `Reprlib.repr` uses |
| `r.repr_str(x, level)`, `repr_list`, `repr_int`, `repr_instance` and the rest | the same; a subclass overrides one, or adds `repr_Money(self, x, level)` for a class of its own | a `str` |
| `r.maxlist`, `r.maxlist = 3`, and every other limit, `r.fillvalue`, `r.indent` | the same | an `int`; a `str`; `None`, an `int` or a `str` |

A `list` or a `Dict` that holds itself is shortened as Python's is, `[1, [1, [...]]]`. `Reprlib.repr` answers about its argument, where every other class answers `repr()` with its own name, as `Operator.not_` does. A wrong kind is refused in POOP's words: `Reprlib.Repr(maxlist="a")` answers `#Repr's maxlist must be an int, got a str`. `Reprlib.recursive_repr(fillvalue="...")` answers a block: sent a method, it answers a block that answers `fillvalue` when the method is called again on the same object while it runs ([ADR 208](doc/adr/0208-a-decorator-a-mirror-holds-answers-a-block-a-program-sends-the-target.md)). A class keeps it under a name of its own and sends that name from `repr`. The `repr_TYPE` methods a Python subclass of `Repr` adds have no POOP form.

### `Plistlib`

Python's `plistlib` module, as a class with no instances ([ADR 163](doc/adr/0163-plistlib-is-an-injected-class-mirroring-the-plistlib-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `plistlib.loads(value, *, fmt, aware_datetime)` | `Plistlib.loads(...)`; `value` a `bytes` or a `str` | a `Dict`, a `list`, a `str`, an `int`, a `float`, a `bool`, a `bytes`, a `DateTime` or a `UID` |
| `plistlib.load(fp, *, fmt, aware_datetime)` | `Plistlib.load(...)`; `fp` a `File` opened as bytes | the same |
| `plistlib.dumps(value, *, fmt, sort_keys, skipkeys, aware_datetime)` | `Plistlib.dumps(...)` | a `bytes` |
| `plistlib.dump(value, fp, *, fmt, sort_keys, skipkeys, aware_datetime)` | `Plistlib.dump(...)` | `None` |
| `plistlib.FMT_XML`, `plistlib.FMT_BINARY` | `Plistlib.FMT_XML`, `Plistlib.FMT_BINARY` | a `PlistFormat`, which prints as Python's does and answers `value` |
| `plistlib.UID(data)`, `uid.data`, `int(uid)` | `Plistlib.UID(data)`, `uid.data`, `int(uid)` | a `UID`, equal to another of the same `data`; an `int` |
| `plistlib.InvalidFileException` | `Plistlib.InvalidFileException` | the class of a failure to read, under `ValueError` |

A `tuple` is written as an array and read back as a `list`, as in Python. `plistlib`'s own failures keep their sentences: `Plistlib.loads(b"nope")` is `InvalidFileException: Invalid file`, and a value with no property-list form is `TypeError: unsupported type: set`, naming the class as a program spells it. A wrong kind is refused in POOP's words: `Plistlib.load(5)` answers `#load's fp must be a file opened as bytes, got an int`. `dict_type` takes a Python class and has no POOP form.

### `Dbm`

Python's `dbm` module, as a class with no instances ([ADR 164](doc/adr/0164-dbm-is-an-injected-class-mirroring-the-dbm-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `dbm.open(file, flag, mode)` | `Dbm.open(...)`; `file` a `str` or a `Path` | a `Database` |
| `dbm.whichdb(filename)` | `Dbm.whichdb(...)` | a `str` naming the backend, `""` or `None` |
| `db[key]`, `db[key] = value`, `key in db`, `len(db)` | `db.at(key)`, `db.at_put(key, value)`, `db.includes(key)`, `db.len()` | a `bytes`; the value; a `bool`; an `int` |
| `del db[key]` | `db.pop(key)`, or `db.pop(key, default)` | the value removed |
| `db.get(key, default)`, `db.setdefault(key, default)`, `db.popitem()`, `db.clear()` | the same | a `bytes` or the default; a `bytes`; a `(key, value)` tuple; `None` |
| `db.keys()`, `db.values()`, `db.items()` | the same | a `list` of `bytes`; of `(key, value)` tuples |
| `for key in db`, `sorted(db)`, `db.update({...})` | `db.do(lambda key: …)`, `db.sorted()`, `db.update({...})` | the keys, as `bytes` |
| `db.close()`, `with dbm.open(...) as db:` | `db.close()`, `With(lambda: Dbm.open(...)).do(lambda db: ...)` | `None` |
| `dbm.error` | `Dbm.error` | the class of `dbm`'s failures |

A key or a value is a `str` or a `bytes`, a `str` stored as its UTF-8 bytes, and is read back as a `bytes`, as in Python. The disk is reached with no sandbox, as `Path` reaches it. `dbm`'s own failures keep their sentences, and a backend's failure is raised as `Dbm.error` too: `Dbm.open("nope")` is `error: db file doesn't exist; use 'c' or 'n' flag to create a new db`, and writing a database opened to read is `error: attempt to write a readonly database`. A missing key is `KeyError: Database has no key b'x'`. A wrong kind is refused in POOP's words: `db.at(5)` answers `#at's key must be a str or bytes, got an int`.

### `Locale`

Python's `locale` module, as a class with no instances ([ADR 165](doc/adr/0165-locale-is-an-injected-class-mirroring-the-locale-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `locale.setlocale(category, locale)` | `Locale.setlocale(...)`; `locale` a `str`, a `(language, encoding)` tuple or `None` | the setting, a `str` |
| `locale.getlocale(category)`, `locale.getdefaultlocale(envvars)` | the same | a `(language, encoding)` tuple, `None` where unknown |
| `locale.getencoding()`, `locale.getpreferredencoding(do_setlocale)`, `locale.normalize(localename)` | the same | a `str` |
| `locale.localeconv()` | `Locale.localeconv()` | a `Dict` |
| `locale.strcoll(os1, os2)`, `locale.strxfrm(string)` | the same | an `int`; a `str` |
| `locale.str(val)`, `locale.atof(string, func=float)`, `locale.atoi(string)` | the same; `func` a class or a block over the text | a `str`; a `float`, or what `func` answers; an `int` |
| `locale.localize(string, grouping, monetary)`, `locale.delocalize(string)` | the same | a `str` |
| `locale.nl_langinfo(key)`, `locale.DAY_1`, `CODESET`, `RADIXCHAR` and the rest | the same | a `str`; an `int` |
| `locale.format_string(f, val, grouping, monetary)`, `locale.currency(val, symbol, grouping, international)` | the same; `val` is what `%` takes: one value, a `tuple` of them or a mapping | a `str` |
| `locale.LC_CTYPE`, `LC_COLLATE`, `LC_TIME`, `LC_MONETARY`, `LC_NUMERIC`, `LC_ALL`, `LC_MESSAGES`, `CHAR_MAX` | `Locale.LC_CTYPE`, and so on | an `int` |
| `locale.Error` | `Locale.Error` | the class of `locale`'s failures |

`setlocale` changes the locale of the whole process, as Python's does; the locales a program can choose are those installed on the machine. `locale`'s own failures keep their sentences: `Locale.setlocale(Locale.LC_ALL, "xx")` is `Error: unsupported locale setting`, and `Locale.currency(5)` under the `C` locale is `ValueError: Currency formatting is not possible using the 'C' locale.` `getdefaultlocale` answers without the warning Python prints for it. A wrong kind is refused in POOP's words: `Locale.atof(5)` answers `#atof's string must be a str, got an int`.

### `Gettext`

Python's `gettext` module, as a class with no instances ([ADR 166](doc/adr/0166-gettext-is-an-injected-class-mirroring-part-of-the-gettext-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `gettext.translation(domain, localedir, languages, fallback)`, `gettext.Catalog(...)` | `Gettext.translation(...)`, `Gettext.Catalog(...)`; `localedir` a `str` or a `Path`, `languages` a collection of `str`s | a `GNUTranslations`, or a `NullTranslations` when `fallback` finds none |
| `gettext.find(domain, localedir, languages, all)` | `Gettext.find(...)` | a `str`, `None`, or a `list` of `str`s with `all=True` |
| `gettext.NullTranslations(fp)`, `gettext.GNUTranslations(fp)` | `Gettext.NullTranslations(...)`, `Gettext.GNUTranslations(f)`; `fp` a `File` opened as bytes | a catalog |
| `t.gettext(message)`, `t.ngettext(singular, plural, n)`, `t.pgettext(context, message)`, `t.npgettext(context, singular, plural, n)` | the same | a `str` |
| `t.add_fallback(other)`, `t.info()`, `t.charset()` | the same | `None`; a `Dict` of the catalog's headers; a `str` or `None` |
| `gettext.textdomain(domain)`, `gettext.bindtextdomain(domain, localedir)` | the same | a `str` |
| `gettext.gettext`, `dgettext`, `ngettext`, `dngettext`, `pgettext`, `dpgettext`, `npgettext`, `dnpgettext` | `Gettext.gettext(...)`, and so on, over the domain `textdomain` sets | a `str` |

A catalog is read from disk with no sandbox, as `Path` reads it. A missing catalog is `FileNotFoundError: No translation file found for domain: 'app'`, and a damaged one `OSError: Bad magic number: 'bad.mo'`. A wrong kind is refused in POOP's words: `Gettext.gettext(5)` answers `#gettext's message must be a str, got an int`. `install` and `t.install` bind `_` into Python's builtins, which no POOP program reaches; `class_` takes a Python class. Neither has a POOP form.

### `Codecs`

Python's `codecs` module, as a class with no instances, over every codec Python has and every codec a program registers ([ADR 167](doc/adr/0167-codecs-is-an-injected-class-mirroring-part-of-the-codecs-module.md), [ADR 214](doc/adr/0214-text-is-coded-in-every-encoding-python-has.md), [ADR 215](doc/adr/0215-a-program-registers-its-own-codec.md), [ADR 216](doc/adr/0216-a-program-adds-and-reads-error-handlers.md)).

| Python | POOP | Answers |
|---|---|---|
| `codecs.encode(obj, encoding, errors)`, `codecs.decode(obj, encoding, errors)` | `Codecs.encode(...)`, `Codecs.decode(...)`; `obj` a `str`, or `bytes` to decode | a `bytes`; a `str` |
| `codecs.lookup(encoding)` | `Codecs.lookup(...)` | a `CodecInfo`, with `name`, and `encode` and `decode` answering `(result, length consumed)` |
| `codecs.getencoder(encoding)`, `codecs.getdecoder(encoding)` | the same | a block over `input, errors`, answering what `CodecInfo`'s answer |
| `codecs.getincrementalencoder(encoding)(errors)`, `codecs.getincrementaldecoder(encoding)(errors)` | the same | an `IncrementalEncoder` or `IncrementalDecoder`, answering `encode(input, final)` or `decode(input, final)`, `reset`, and an encoder's `getstate` and `setstate` |
| `codecs.iterencode(iterator, encoding, errors)`, `codecs.iterdecode(...)` | the same; `iterator` a collection | a `list` of the non-empty pieces |
| `codecs.BOM_UTF8`, `BOM_UTF16`, `BOM_UTF16_LE`, and the other byte-order marks | `Codecs.BOM_UTF8`, and so on | a `bytes` |
| `codecs.CodecInfo(encode, decode, streamreader, streamwriter, incrementalencoder, incrementaldecoder, name)` | `Codecs.CodecInfo(...)`; `encode` and `decode` blocks answering `(result, length consumed)`, the incremental coders blocks or classes over `errors`; no stream reader or writer | a `CodecInfo` |
| `codecs.register(search_function)`, `codecs.unregister(search_function)` | `Codecs.register(...)`, `Codecs.unregister(...)`; a block over the encoding's name answering a `CodecInfo` or `None` | `None` |
| `codecs.register_error(name, error_handler)` | `Codecs.register_error(...)`; a block over the caught error answering `(replacement, position)` | `None` |
| `codecs.lookup_error(name)` | `Codecs.lookup_error(...)` | the block a program registered, or a block over one of Python's handlers |
| `codecs.strict_errors(exception)`, `ignore_errors`, `replace_errors`, `xmlcharrefreplace_errors`, `backslashreplace_errors`, `namereplace_errors` | `Codecs.replace_errors(e)`, and so on; `e` a caught `UnicodeError` or one built | `(replacement, position)`; `strict_errors` raises `e` |

An encoding or error handler is any Python's registry holds, as `str.encode` takes. A codec takes text or bytes as Python's does, `rot13` text and `base64` bytes, and the wrong one is refused in POOP's words: `Codecs.encode(b"x", "utf-8")` answers `#encode: this codec does not take a Bytes`. A failure is Python's: `Codecs.encode("a", "nope")` is `LookupError: unknown encoding: nope`, and text an encoding cannot carry is a `UnicodeEncodeError`, which a handler reads `encoding`, `object`, `start`, `end` and `reason` from.

A program's codec is two blocks: each is handed the text or bytes, and the error handler only when the caller named one, as Python hands its codec functions. Once registered it is found by name by `str.encode`, `bytes.decode`, `Codecs` and `Path.open`, for the rest of the process unless it is unregistered, as in Python. An incremental coder is any object that answers `encode(input, final)` or `decode(input, final)`; `reset`, `getstate` and `setstate` are optional. A program's error handler is handed the error as an `except_` handler is, reading `start`, `end` and `object` from it, and is used by every `encode` and `decode` that names it; Python has no way to remove one. `UnicodeEncodeError("ascii", "é", 0, 1, "bad")` builds an error to hand Python's handlers, as in Python. `open` and `EncodedFile` open or recode a file, which `Path.open` and `Io.TextIOWrapper` do, and the stream classes and the base classes are what a Python class builds on; none has a POOP form.

### `Pickle`

Python's `pickle` module, as a class with no instances ([ADR 168](doc/adr/0168-pickle-is-an-injected-class-mirroring-part-of-the-pickle-module.md), [ADR 217](doc/adr/0217-pickle-loads-any-global-python-s-pickle-loads.md)).

| Python | POOP | Answers |
|---|---|---|
| `pickle.dumps(obj, protocol, fix_imports=...)`, `pickle.dump(obj, file, ...)` | the same; `file` opened as bytes | a `bytes`; `None` |
| `pickle.loads(data, fix_imports=..., encoding=..., errors=...)`, `pickle.load(file, ...)` | the same | the value |
| `pickle.Pickler(file, protocol, fix_imports)` | `Pickle.Pickler(...)` | a `Pickler`, answering `dump(obj)` and `clear_memo()` |
| `pickle.Unpickler(file, fix_imports=..., encoding=..., errors=...)` | `Pickle.Unpickler(...)` | an `Unpickler`, answering `load()` |
| `pickle.PickleError`, `PicklingError`, `UnpicklingError` | `Pickle.PickleError`, and so on | the exceptions |
| `pickle.HIGHEST_PROTOCOL`, `DEFAULT_PROTOCOL`, and the opcodes, `pickle.STOP` and the rest | `Pickle.HIGHEST_PROTOCOL`, and so on | an `int`; a `bytes` |

A value is written as Python writes its native twin, so `Pickle.dumps([1, "a"])` is the bytes `pickle.dumps([1, "a"])` answers, and a pickle of Python's builtins loads as POOP values. An instance of a program class is written as Python writes an instance, its class named as the global `__main__.Point` and its attributes as a `dict`, so the Python program that defines the same class reads it ([ADR 244](doc/adr/0244-pickle-names-a-program-class-as-python-does.md)). A class's `__reduce__`, `__reduce_ex__` and `__getstate__` say what is written instead, as in Python, and a `Random.Random` is written with its state ([ADR 308](doc/adr/0308-pickle-writes-what-a-class-reduces-to.md)). Loading finds every global the data names as Python's `pickle` finds it, and runs what the data calls, `os.system` included, in a Python process of its own when the data names a global other than the natives POOP's values are written as, so what it calls never reaches the interpreter that runs the program ([ADR 232](doc/adr/0232-pickle-runs-a-foreign-global-in-a-process-of-its-own.md)); a name `__main__` holds is found among the running program's top-level classes, as Python finds it in the script that runs, and its instances are made there from POOP values once the data is read. A failure is Python's: a module no one has is `ModuleNotFoundError`, a name the module lacks `AttributeError`. What was read comes back as POOP values, and a value no POOP type twins, such as a Python function or a class the program did not write, is refused, as in `cannot load a builtin_function_or_method — only POOP's values and the program's own classes are loaded`. A member of the program's enum and an instance of a class `namedtuple` built for it are written as Python writes them, by their class's name, and come back as the running program's ([ADR 242](doc/adr/0242-pickle-writes-enum-members-and-named-tuples.md)). A value no POOP type twins, such as a block, a `Counter` or a `deque`, is refused by `dumps` with `Pickle.PicklingError`. The encoding `loads` takes is any Python has. A program's subclass of `Unpickler` that overrides `find_class` is asked about every global the data names before any of them is read, and answers what `super().find_class(module, name)` answers, a `global` or one of its classes; `persistent_id` and `persistent_load` reach a program's overrides too ([ADR 241](doc/adr/0241-pickle-asks-a-program-s-find-class.md)). `PickleBuffer`, `buffer_callback`, `buffers`, `reducer_override` and `dispatch_table` have no POOP form; a subclass of `Pickler` that defines either of the last two is refused.

### `Shelve`

Python's `shelve` module, as a class with no instances, written and read by `Pickle` ([ADR 169](doc/adr/0169-shelve-is-an-injected-class-mirroring-part-of-the-shelve-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `shelve.open(filename, flag="c", protocol=None, writeback=False)` | `Shelve.open(...)`; `filename` a `str` or a `Path` | a `Shelf` |
| `db[key]`, `db[key] = value`, `key in db`, `del db[key]` | `db.at(key)`, `db.at_put(key, value)`, `db.includes(key)`, `db.pop(key)` | the value; the value; a `bool`; the value |
| `db.get(key, default)`, `db.setdefault(key, default)`, `db.pop(key, default)`, `db.popitem()` | the same | the value; a `(key, value)` tuple |
| `db.keys()`, `db.values()`, `db.items()`, `len(db)`, `db.clear()` | the same; `db.len()` | a `list`; an `int`; `None` |
| `db.update(other, **pairs)`, `db.reorganize()` | the same | `None` |
| `db.sync()`, `db.close()`, `with shelve.open(...) as db:` | the same; `With(lambda: Shelve.open(...)).do(lambda db: ...)` | `None` |
| `shelve.ShelveError` | `Shelve.ShelveError` | the exception |

A key is a `str`, and a value anything `Pickle.dumps` writes: POOP's values and the program's own classes and their instances. Loading reads what `Pickle.loads` reads, and refuses a value no POOP type twins. A missing key is a `KeyError`, `Shelf has no key 'z'`; a closed shelf refuses with `invalid operation on closed shelf`; and the database's own failures are `Dbm.error`, as `Dbm`'s are. `Shelf`'s constructor over a mapping, `BsdDbShelf` and `DbfilenameShelf` have no POOP form, nor do `serializer` and `deserializer`.

### `Poplib`

Python's `poplib` module, as a class with no instances ([ADR 171](doc/adr/0171-poplib-is-an-injected-class-mirroring-the-poplib-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `poplib.POP3(host, port=110, timeout=...)` | `Poplib.POP3(...)` | a session, connected |
| `poplib.POP3_SSL(host, port=995, *, timeout=..., context=None)` | `Poplib.POP3_SSL(...)`; `context` an `SSLContext` or none; none is the module's own default, which checks no certificate, as Python's does | a session over TLS |
| `pop.user(u)`, `pop.pass_(p)`, `pop.apop(u, p)`, `pop.rpop(u)` | the same | the reply, a `bytes` |
| `pop.stat()` | the same | a `(count, size)` tuple of `int`s |
| `pop.list(which=None)`, `pop.uidl(which=None)`, `pop.retr(which)`, `pop.top(which, howmuch)` | the same | a `(reply, lines, octets)` tuple, or the reply alone for one message |
| `pop.dele(which)`, `pop.noop()`, `pop.rset()`, `pop.utf8()`, `pop.stls(context=None)`, `pop.quit()` | the same | the reply |
| `pop.capa()` | the same | a `dict` of `str` to a `list` of `str` |
| `pop.getwelcome()`, `pop.welcome`, `pop.host`, `pop.port` | the same | the greeting; the address |
| `pop.set_debuglevel(level)`, `pop.close()` | the same | `None` |
| `poplib.error_proto`, `POP3_PORT`, `POP3_SSL_PORT` | `Poplib.error_proto`, `Poplib.POP3_PORT`, `Poplib.POP3_SSL_PORT` | the exception; `110`; `995` |

A reply that starts with `-ERR` is raised as `Poplib.error_proto`, its message the reply; a failure of the connection is an `OSError`, as `Urllib.request` raises it. A wrong kind is refused in POOP's words: `pop.retr("x")` answers `#retr's which must be an int, got a str`. `pop.encoding`, what a command is coded in, may be assigned. A program's subclass overrides what the session sends itself, as in Python ([ADR 332](doc/adr/0332-a-session-sends-itself-what-a-program-s-class-overrides.md)).

### `Smtplib`

Python's `smtplib` module, as a class with no instances ([ADR 172](doc/adr/0172-smtplib-is-an-injected-class-mirroring-the-smtplib-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `smtplib.SMTP(host="", port=0, local_hostname=None, timeout=..., source_address=None)` | `Smtplib.SMTP(...)`; `With` sends `QUIT` at the end | a session, connected when given a host |
| `smtplib.SMTP_SSL(..., *, context=None)` | `Smtplib.SMTP_SSL(...)`; `context` an `SSLContext` or none; none is the module's own default, which checks no certificate, as Python's does | a session over TLS |
| `s.connect(host, port)`, `s.helo(name)`, `s.ehlo(name)`, `s.login(user, password)`, `s.starttls()` | the same | a `(code, bytes)` reply |
| `s.auth(mechanism, authobject)` | `s.auth("PLAIN", lambda challenge=None: ...)` | the reply |
| `s.sendmail(from_addr, to_addrs, msg, mail_options=(), rcpt_options=())`, `s.send_message(msg, ...)` | the same; `msg` a `str` or `bytes`, or a `Message`; `to_addrs` a `str` or a collection of them | a `dict` of refused recipients |
| `s.verify(a)`, `s.expn(a)`, `s.mail(a)`, `s.rcpt(a)`, `s.data(msg)`, `s.docmd(cmd)`, `s.getreply()`, `s.rset()`, `s.noop()`, `s.quit()` | the same | a `(code, bytes)` reply |
| `s.has_extn(name)`, `s.ehlo_or_helo_if_needed()`, `s.putcmd(cmd)`, `s.send(s)`, `s.close()`, `s.set_debuglevel(n)` | the same | a `bool`; `None` |
| `s.auth_plain(challenge=None)`, `s.auth_login(challenge=None)`, `s.auth_cram_md5(challenge=None)` | the same; `s.auth("PLAIN", s.auth_plain)`, once `s.user` and `s.password` are set | a `str`, or `None` |
| `s.vrfy(a)`, `s.help(args="")` | the same | the reply; its text, a `bytes` |
| `s.local_hostname`, `s.does_esmtp`, `s.timeout`, `s.debuglevel`, `s.default_port`, `s.ehlo_msg`, `s.user`, `s.password` | the same | attributes, which may be assigned |
| `s.esmtp_features`, `s.ehlo_resp`, `s.helo_resp` | the same | attributes |
| `smtplib.quoteaddr(a)`, `smtplib.quotedata(d)` | `Smtplib.quoteaddr(a)`, `Smtplib.quotedata(d)` | a `str` |
| `smtplib.SMTPException` and its nine subclasses, `SMTP_PORT`, `SMTP_SSL_PORT` | `Smtplib.SMTPException`, and so on | the exceptions; `25`; `465` |

`SMTPException` is an `OSError`, as in Python, and its subclasses keep their fields as attributes: `smtp_code` and `smtp_error`, `sender`, `recipients`. A wrong kind is refused in POOP's words: `smtp.sendmail("a", "b", 1)` answers `#sendmail's msg must be a str or a bytes, got an int`. A program's subclass overrides what the session sends itself, as in Python ([ADR 332](doc/adr/0332-a-session-sends-itself-what-a-program-s-class-overrides.md)): with a `sendmail` that sends nothing, `send_message` sends nothing.

### `Imaplib`

Python's `imaplib` module, as a class with no instances ([ADR 173](doc/adr/0173-imaplib-is-an-injected-class-mirroring-the-imaplib-module.md), [ADR 225](doc/adr/0225-imaplib-speaks-to-a-command-through-imap4-stream.md), [ADR 285](doc/adr/0285-a-time-for-imap-given-as-a-str-must-already-be-quoted.md)).

| Python | POOP | Answers |
|---|---|---|
| `imaplib.IMAP4(host="", port=143, timeout=None)` | `Imaplib.IMAP4(...)`; `With` logs out at the end | a session, connected |
| `imaplib.IMAP4_SSL(host="", port=993, *, ssl_context=None, timeout=None)` | `Imaplib.IMAP4_SSL(...)`; `ssl_context` an `SSLContext` or none; none is the module's own default, which checks no certificate, as Python's does | a session over TLS |
| `imaplib.IMAP4_stream(command)` | `Imaplib.IMAP4_stream(command)`; `command` a `str` the shell runs | a session over the command's standard input and output, with `command` as an attribute |
| `imap.login(user, password)`, `imap.select(mailbox, readonly)`, `imap.search(charset, *criteria)`, `imap.fetch(set, parts)`, `imap.store(set, command, flags)`, `imap.list()`, `imap.status(mailbox, names)`, `imap.logout()`, and the other commands | the same, with the same names for the arguments: `imap.select("INBOX", readonly=True)`; those IMAP defines in capitals too, `imap.SELECT(...)` | a `(typ, data)` tuple |
| `imap.append(mailbox, flags, date_time, message)` | the same; `message` a `bytes` | a `(typ, data)` tuple |
| `imap.authenticate(mechanism, authobject)` | `imap.authenticate("PLAIN", lambda challenge: ...)` | a `(typ, data)` tuple |
| `imap.uid(command, *args)`, `imap.response(code)`, `imap.starttls()` | the same | a `(typ, data)` tuple |
| `imap.read(size)`, `imap.readline()`, `imap.send(data)`, `imap.shutdown()` | the same | a `bytes`; `None` |
| `imap.host`, `imap.port`, `imap.state`, `imap.welcome`, `imap.capabilities`, `imap.PROTOCOL_VERSION`, `imap.utf8_enabled` | the same | attributes |
| `imap.debug` | the same | an attribute, which may be assigned |
| `IMAP4.error`, `IMAP4.abort`, `IMAP4.readonly` | `Imaplib.IMAP4.error`, and so on | the exceptions |
| `Internaldate2tuple(resp)`, `Int2AP(num)`, `ParseFlags(resp)`, `Time2Internaldate(date_time)` | `Imaplib.Internaldate2tuple(...)`, and so on | a `struct_time` or `None`; a `bytes`; a `tuple` of `bytes`; a `str` |

A `NO` or `BAD` reply is raised as `Imaplib.IMAP4.error`, and a lost connection as `IMAP4.abort`. A wrong kind is refused in POOP's words: `imap.append("INBOX", None, None, "x")` answers `#append's message must be a bytes, got a str`. A `str` date is taken as the server writes it, double quotes included, as in Python: `Imaplib.Time2Internaldate("01-Jan-2026 10:00:00 +0000")` answers `#Time2Internaldate's date_time str must already be quoted, as in '"01-Jan-2026 10:00:00 +0000"', got '01-Jan-2026 10:00:00 +0000'`, where Python says `date_time not of a known type`. `idle`, `open`, `socket`, `file` and `print_log` have no POOP form. A program's subclass overrides what the session sends itself, as in Python ([ADR 332](doc/adr/0332-a-session-sends-itself-what-a-program-s-class-overrides.md)).

### `Ftplib`

Python's `ftplib` module, as a class with no instances ([ADR 174](doc/adr/0174-ftplib-is-an-injected-class-mirroring-the-ftplib-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `ftplib.FTP(host="", user="", passwd="", acct="", timeout=..., source_address=None, *, encoding="utf-8")` | `Ftplib.FTP(...)`; `With` sends `QUIT` at the end | a session |
| `ftplib.FTP_TLS(..., *, context=None, ...)`, `ftp.auth()`, `ftp.prot_p()`, `ftp.prot_c()`, `ftp.ccc()`, `ftp.login(user, passwd, acct, secure=True)` | the same; `secure=False` logs in without securing the control line first; `context` an `SSLContext` or none; none is the module's own default, which checks no certificate, as Python's does | a session over TLS; the reply |
| `ftp.connect(host, port)`, `ftp.login(user, passwd, acct)`, `ftp.acct(p)`, `ftp.sendcmd(cmd)`, `ftp.voidcmd(cmd)`, `ftp.abort()` | the same | the reply, a `str` |
| `ftp.retrbinary(cmd, callback, blocksize=8192, rest=None)`, `ftp.retrlines(cmd, callback=None)` | the same; `callback` a block over `bytes` or a `str` | the reply |
| `ftp.storbinary(cmd, fp, blocksize=8192, callback=None, rest=None)`, `ftp.storlines(cmd, fp, callback=None)` | the same; `fp` a `File` opened as binary | the reply |
| `ftp.nlst(*args)`, `ftp.dir(*args, callback)`, `ftp.mlsd(path="", facts=[])` | the same | a `list` of `str`; `None`; a `list` of `(name, facts)` tuples |
| `ftp.rename(a, b)`, `ftp.delete(f)`, `ftp.cwd(p)`, `ftp.mkd(p)`, `ftp.rmd(p)`, `ftp.pwd()`, `ftp.size(f)`, `ftp.quit()` | the same | the reply, a path or an `int` |
| `ftp.getwelcome()`, `ftp.set_debuglevel(n)`, `ftp.set_pasv(b)`, `ftp.close()` | the same | the greeting; `None` |
| `ftp.putcmd(line)`, `ftp.putline(line)`, `ftp.getresp()`, `ftp.voidresp()`, `ftp.getline()`, `ftp.getmultiline()`, `ftp.sanitize(s)`, `ftp.debug(n)` | the same | `None`; the reply |
| `ftp.host`, `ftp.port`, `ftp.encoding`, `ftp.passiveserver`, `ftp.timeout`, `ftp.debugging`, `ftp.maxline`, `ftp.trust_server_pasv_ipv4_address` | the same | attributes, which may be assigned |
| `ftp.welcome` | the same | an attribute |
| `ftplib.Error`, `error_reply`, `error_temp`, `error_perm`, `error_proto`, `all_errors`, `FTP_PORT` | `Ftplib.Error`, and so on | the exceptions; a `tuple` of classes; `21` |

A `4xx` reply is `error_temp`, a `5xx` one `error_perm`, as in Python. A wrong kind is refused in POOP's words: `ftp.storbinary("STOR a", "x")` answers `#storbinary's fp must be a file opened as bytes, got a str`. A program's subclass overrides what the session sends itself, as in Python ([ADR 332](doc/adr/0332-a-session-sends-itself-what-a-program-s-class-overrides.md)), and a `port` in its body is the one it connects to.

### `Socketserver`

Python's `socketserver` module, as a class with no instances ([ADR 175](doc/adr/0175-socketserver-serves-through-a-program-s-handler-class.md), [ADR 224](doc/adr/0224-socketserver-forks-a-child-per-request.md)).

| Python | POOP | Answers |
|---|---|---|
| `TCPServer(server_address, RequestHandlerClass, bind_and_activate=True)`, `UDPServer`, `ThreadingTCPServer`, `ThreadingUDPServer`, `ForkingTCPServer`, `ForkingUDPServer` | `Socketserver.TCPServer(("127.0.0.1", 9000), Handler)`, and so on | a server, listening |
| `UnixStreamServer(path, ...)`, `UnixDatagramServer`, `ThreadingUnixStreamServer`, `ThreadingUnixDatagramServer`, `ForkingUnixStreamServer`, `ForkingUnixDatagramServer` | the same; `path` a `str`, a `bytes` or a `Path` | a server, bound to the path |
| `class S(ForkingMixIn, TCPServer): ...` | `class S(Socketserver.ForkingMixIn, Socketserver.TCPServer)` | a server that handles each request in a child process |
| `class S(TCPServer): allow_reuse_address = True` | the same, on the class or the server; also `address_family`, `socket_type`, `allow_reuse_port`, `request_queue_size`, `timeout`, `max_packet_size`, `daemon_threads`, `block_on_close`, `max_children` | a server class |
| `server.serve_forever(poll_interval=0.5)`, `handle_request()`, `shutdown()`, `server_close()`, `server_bind()`, `server_activate()`, `fileno()` | the same; `With` closes it; `shutdown` waits until a `serve_forever` running on a `Threading.Thread` stops, as in Python (ADR 231) | `None`; an `int` |
| `server.server_address`, `server.timeout`, `server.socket`, `server.RequestHandlerClass` | the same | attributes; the last three may be assigned |
| `class S(TCPServer): def verify_request(self, request, client_address): ...`, and `process_request`, `finish_request`, `handle_error`, `shutdown_request`, `close_request`, `handle_timeout`, `service_actions`, `get_request`, `process_request_thread`, `server_bind`, `server_activate`, `server_close` | the same; `super()` reaches Python's ([ADR 240](doc/adr/0240-a-server-s-hooks-reach-the-program-s-overrides.md)) | called by the server, as in Python |
| `class H(BaseRequestHandler): def handle(self): ...`, and `setup`, `finish` | the same, with `StreamRequestHandler` and `DatagramRequestHandler` | a handler class |
| `self.request`, `self.client_address`, `self.server` | the same | a `socket`, or a `(bytes, socket)` tuple for a datagram; the address; the server |
| `self.rfile`, `self.wfile`, `self.connection`, `self.packet`, `self.socket` | the same | binary `File`s; a `socket`; a `bytes` |
| `sock.recv(n)`, `sock.sendall(b)` and every other message of Python's socket | the same, as `Socket`'s sockets answer them (ADR 255) | Python's answer |

A handler class is built by the server alone: `Socketserver.StreamRequestHandler()` is refused, and so is `BaseServer`. An error inside `handle` is printed by the server to standard error, as in Python. `ThreadingMixIn` has no POOP form.

### `Socket`

Python's `socket` module, as a class with no instances ([ADR 255](doc/adr/0255-socket-mirrors-python-s-socket-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `socket.socket(family=AF_INET, type=SOCK_STREAM, proto=0, fileno=None)`, `socket.SocketType` | `Socket.socket(Socket.AF_INET, Socket.SOCK_STREAM)`, and so on | a `socket`; `With` closes it |
| `create_connection(address, timeout, source_address)`, `create_server(address, ...)`, `socketpair()`, `fromfd(fd, family, type)` | the same | a `socket`; a pair of them |
| `getaddrinfo`, `gethostname`, `gethostbyname`, `gethostbyname_ex`, `gethostbyaddr`, `getfqdn`, `getnameinfo`, `getservbyname`, `getservbyport`, `getprotobyname`, `inet_aton`, `inet_ntoa`, `inet_pton`, `inet_ntop`, `htons` and the rest of the module's functions | the same, Python's own | Python's answer, as POOP values; a family or kind as its enum member |
| `AF_INET`, `SOCK_STREAM`, `SOL_SOCKET`, `SO_REUSEADDR` and every other constant; `AddressFamily`, `SocketKind`, `MsgFlag`, `AddressInfo`; `has_ipv6` | `Socket.AF_INET`, and so on | the enum member, or the `int` |
| `sock.bind`, `listen`, `accept`, `connect`, `connect_ex`, `send`, `sendall`, `sendto`, `sendmsg`, `sendfile`, `recv`, `recvfrom`, `recv_into`, `recvfrom_into`, `recvmsg`, `setsockopt`, `getsockopt`, `settimeout`, `gettimeout`, `setblocking`, `shutdown`, `close`, `detach`, `dup`, `fileno` and the rest | the same; `recv_into` fills the program's `bytearray` | Python's answer; `accept` a `(socket, address)` tuple |
| `sock.makefile(mode="r", ...)` | the same | a `File` |
| `sock.family`, `type`, `proto`, `timeout` | the same | attributes |
| `socket.error`, `socket.timeout`, `socket.gaierror`, `socket.herror` | `Socket.error` (`OSError`), `Socket.timeout` (`TimeoutError`), `Socket.gaierror`, `Socket.herror` | exception classes |

`Socket()` is refused: send its functions to the class. `CAPI`, the capsule C extensions read, stays out. A kind a function refuses is refused in POOP's words, as `#inet_aton cannot take an int`.

### `Select`

Python's `select` module, as a class with no instances ([ADR 256](doc/adr/0256-select-mirrors-python-s-select-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `select.select(rlist, wlist, xlist, timeout=None)` | `Select.select([sock], [], [], 1.0)`; the lists hold sockets, files, descriptors and any object that answers `fileno` | a `tuple` of three `list`s of the program's own objects |
| `select.poll()`; `p.register(fd, eventmask)`, `modify`, `unregister`, `poll(timeout)` | the same; `fd` a socket, a file or an `int` | a `poll`; `None`; a `list` of `(fd, event)` tuples |
| `select.epoll(sizehint=-1, flags=0)`, `epoll.fromfd(fd)`; `register`, `modify`, `unregister`, `poll`, `close`, `fileno`, `closed` | the same; `With` closes it | an `epoll` |
| `POLLIN`, `EPOLLIN`, `PIPE_BUF` and every other constant; `select.error` | `Select.POLLIN`, and so on; `Select.error` (`OSError`) | an `int`; the class |

`Select()` is refused: send its functions to the class. `devpoll` and `kqueue`, which Python has only on Solaris, macOS and the BSDs, are not mirrored yet. An item of `select`'s lists that is not a socket, a file or a descriptor is refused as `#select's lists hold sockets, files and descriptors, got a float`.

### `Selectors`

Python's `selectors` module, as a class with no instances ([ADR 352](doc/adr/0352-selectors-mirrors-python-s-selectors-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `selectors.DefaultSelector()`, `SelectSelector()`, `PollSelector()`, `EpollSelector()`, `DevpollSelector()`, `KqueueSelector()` | `Selectors.DefaultSelector()`, and so on, those the system has | a selector; `With` closes it |
| `sel.register(fileobj, events, data=None)`, `sel.modify(fileobj, events, data=None)`, `sel.unregister(fileobj)`, `sel.get_key(fileobj)` | the same; `fileobj` a socket, a file, an `int` or an object that answers `fileno` | a `SelectorKey`: `fileobj`, `fd`, `events` and `data` |
| `sel.select(timeout=None)` | the same | a `list` of `(key, events)` tuples |
| `sel.get_map()` | the same; `m[f]` is `m.at(f)` | a live, read-only mapping, or `None` once closed |
| `sel.close()`, `sel.fileno()` | the same; `fileno` where Python's has it | `None`; an `int` |
| `class Mine(selectors.BaseSelector)` | `class Mine(Selectors.BaseSelector)` | a class that answers `register`, `unregister`, `select` and `get_map` |
| `selectors.EVENT_READ`, `selectors.EVENT_WRITE` | `Selectors.EVENT_READ`, `Selectors.EVENT_WRITE` | an `int` |

A file registered twice, or one that is not registered, raises `KeyError`, and one with no descriptor `ValueError`, as in Python: `Invalid file object: 'a'`.

### `Xmlrpc`

Python's `xmlrpc` package, as a class with no instances holding `client` and `server` ([ADR 176](doc/adr/0176-xmlrpc-is-an-injected-class-holding-client-and-server.md)).

| Python | POOP | Answers |
|---|---|---|
| `xmlrpc.client.ServerProxy(uri, allow_none=False, use_datetime=False, use_builtin_types=False, *, headers=())` | `Xmlrpc.client.ServerProxy(uri)`, and so on; `transport` none, `context` an `SSLContext` or none | a proxy |
| `proxy.add(2, 3)`, `proxy.system.listMethods()` | the same | the result, as a POOP value |
| `proxy("close")()`, `with proxy:` | `proxy("close")()`, `With` | `None` |
| `xmlrpc.client.MultiCall(proxy)`; `calls.add(1, 2)`; `calls()` | the same | a `list` of the results |
| `xmlrpc.client.DateTime(value)`, `Binary(data)` | `Xmlrpc.client.DateTime("20260101T10:00:00")`, `Xmlrpc.client.Binary(b"...")` | `value`, `timetuple()`; `data`. A `DateTime` is ordered against another, a `str` or a `datetime` |
| `Fault`, `ProtocolError`, `ResponseError`, `Error` | `Xmlrpc.client.Fault`, and so on | `Fault(402, "text")` answers `faultCode` and `faultString`, and one raised by a server's method reaches the client; `ProtocolError` answers `url`, `errcode`, `errmsg` and `headers` |
| `dumps(params, methodname=None, methodresponse=None, encoding=None, allow_none=False)`, `loads(data)` | the same; `params` a `tuple` | a `str`; a `(params, methodname)` tuple |
| `xmlrpc.server.SimpleXMLRPCServer(addr, requestHandler=None, logRequests=True, allow_none=False, encoding=None, bind_and_activate=True, use_builtin_types=False)`, `DocXMLRPCServer` | `Xmlrpc.server.SimpleXMLRPCServer(("127.0.0.1", 8000))`, and so on | a server, listening |
| `server.register_function(f, name)`, `register_instance(obj, allow_dotted_names=False)`, `register_introspection_functions()`, `register_multicall_functions()` | the same; `name` required for a lambda | the block; `None` |
| `server.serve_forever(poll_interval=0.5)`, `handle_request()`, `shutdown()`, `server_close()`, `fileno()` | the same; `With` closes it; `shutdown` waits until a `serve_forever` running on a `Threading.Thread` stops, as in Python (ADR 231) | `None`; an `int` |
| `server.server_address`, `server.timeout`, `server.socket`, `server.RequestHandlerClass` | the same | attributes; the last three may be assigned |
| `set_server_title(t)`, `set_server_name(n)`, `set_server_documentation(d)` | the same, on a `DocXMLRPCServer` | `None` |
| `class H(SimpleXMLRPCRequestHandler): rpc_paths = ("/api",)` | the same, with `DocXMLRPCRequestHandler` too | a handler class, under `Http.server.BaseHTTPRequestHandler`; it overrides `do_POST`, `decode_request_content`, `is_rpc_path_valid`, `report_404`, `accept_encodings` and every message of its parent |
| `class S(SimpleXMLRPCServer): ...` | the same | a server class, under `Socketserver.TCPServer`, with its hooks and settings; `system_listMethods`, `system_methodHelp`, `system_methodSignature` and `system_multicall` are its messages |

A registered object answers only the public methods its class defines, never a name starting with `_` and never a message POOP gives every object. `Transport`, `SafeTransport`, the parser and marshaller classes, the CGI handlers, `MultiPathXMLRPCServer`, `SimpleXMLRPCDispatcher` and the documentation generator classes have no POOP form.

### `Stat`

Python's `stat` module, as a class with no instances ([ADR 184](doc/adr/0184-stat-is-an-injected-class-mirroring-the-stat-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `stat.S_IFDIR`, `stat.S_IRWXU`, `stat.ST_MODE`, `stat.UF_HIDDEN`, `stat.FILE_ATTRIBUTE_HIDDEN`, and every other constant | `Stat.S_IFDIR`, and so on | an `int` |
| `stat.S_IMODE(mode)`, `stat.S_IFMT(mode)` | `Stat.S_IMODE(mode)`, `Stat.S_IFMT(mode)` | an `int` |
| `stat.S_ISDIR(mode)`, `S_ISREG`, `S_ISLNK`, `S_ISCHR`, `S_ISBLK`, `S_ISFIFO`, `S_ISSOCK`, `S_ISDOOR`, `S_ISPORT`, `S_ISWHT` | `Stat.S_ISDIR(mode)`, and so on | a `bool` |
| `stat.filemode(mode)` | `Stat.filemode(mode)` | a `str`, as `ls -l` spells it |

A wrong kind is refused in POOP's words: `Stat.filemode("x")` answers `#filemode's mode must be an int, got a str`, and `Stat.S_IFMT(-1)` answers `OverflowError: #S_IFMT's mode must not be negative, got -1`.

### `Getpass`

Python's `getpass` module, as a class with no instances ([ADR 189](doc/adr/0189-getpass-is-an-injected-class-mirroring-the-getpass-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `getpass.getpass(prompt="Password: ", stream=None, *, echo_char=None)` | the same; `stream` a `File` opened as text | the line typed, a `str` |
| `getpass.getuser()` | `Getpass.getuser()` | the login name, a `str` |
| `getpass.GetPassWarning` | `Getpass.GetPassWarning` | the class, under `UserWarning` |

The end of input raises `EOFError`, as `"prompt".input()` does, and `getuser` with no user to name raises `OSError`. A wrong kind is refused in POOP's words: `Getpass.getpass(5)` answers `#getpass's prompt must be a str, got an int`.

### `Pwd`

Python's `pwd` module, as a class with no instances ([ADR 353](doc/adr/0353-pwd-mirrors-python-s-pwd-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `pwd.getpwnam(name)`, `pwd.getpwuid(uid)` | the same | a `struct_passwd`: `pw_name`, `pw_passwd`, `pw_uid`, `pw_gid`, `pw_gecos`, `pw_dir` and `pw_shell` |
| `pwd.getpwall()` | the same | a `list` of them |

A user that is not there raises `KeyError`. A wrong kind is refused in POOP's words: `Pwd.getpwnam(1)` answers `#getpwnam cannot take an int`.

### `Grp`

Python's `grp` module, as a class with no instances ([ADR 354](doc/adr/0354-grp-mirrors-python-s-grp-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `grp.getgrnam(name)`, `grp.getgrgid(id)` | the same | a `struct_group`: `gr_name`, `gr_passwd`, `gr_gid` and `gr_mem`, a `list` of names |
| `grp.getgrall()` | the same | a `list` of them |

A group that is not there raises `KeyError`. A wrong kind is refused in POOP's words: `Grp.getgrgid("0")` answers `#getgrgid cannot take a str`.

### `Termios`

Python's `termios` module, as a class with no instances ([ADR 367](doc/adr/0367-termios-mirrors-python-s-termios-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `termios.tcgetattr(fd)` | the same | a `list` of 7: four `int`s of flags, two speeds and the `list` of control characters |
| `termios.tcsetattr(fd, when, attributes)` | the same | `None` |
| `termios.tcgetwinsize(fd)`, `termios.tcsetwinsize(fd, winsize)` | the same | the rows and the columns, a `tuple`; `None` |
| `termios.tcdrain(fd)`, `termios.tcflush(fd, queue)`, `termios.tcflow(fd, action)`, `termios.tcsendbreak(fd, duration)` | the same | `None` |
| `termios.ECHO`, `termios.VMIN`, `termios.TCSAFLUSH`, … | the same | an `int`, each constant the platform has |
| `termios.error` | the same | the exception a terminal's refusal raises, its `args` the number and the sentence |

`fd` is an `int` or an object that answers `fileno`. A wrong kind is refused in POOP's words: `Termios.tcgetattr("x")` answers `#tcgetattr cannot take a str`, and a `list` of another shape `#tcsetattr's attributes must be a list of 7, as #tcgetattr answers`.

### `Tty`

Python's `tty` module, as a class with no instances ([ADR 368](doc/adr/0368-tty-mirrors-python-s-tty-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `tty.setcbreak(fd, when)`, `tty.setraw(fd, when)` | the same | the attributes the terminal had, as `Termios.tcgetattr` answers them |
| `tty.cfmakecbreak(mode)`, `tty.cfmakeraw(mode)` | the same | `None`; the `list` is changed in place |
| `tty.IFLAG`, `OFLAG`, `CFLAG`, `LFLAG`, `ISPEED`, `OSPEED`, `CC` | the same | an `int`, the attribute's position in the `list` |
| `tty.tcgetattr(fd)`, `tty.ECHO`, and every other name of `termios` | the same | what `Termios` answers |

A wrong kind is refused in POOP's words: `Tty.cfmakeraw(5)` answers `#cfmakeraw's mode must be a list, as Termios.tcgetattr answers, got an int`.

### `Contextvars`

Python's `contextvars` module, as a class with no instances ([ADR 188](doc/adr/0188-contextvars-is-an-injected-class-mirroring-the-contextvars-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `contextvars.ContextVar(name, *, default=...)` | `Contextvars.ContextVar("user", default="nobody")` | a variable; `name` is an attribute |
| `var.get()`, `var.get(default)` | the same | the value in the current context, else `default`, else the variable's default; else a `LookupError` |
| `var.set(value)` | the same | a `Token` |
| `var.reset(token)` | the same | `None`; a token used twice is a `RuntimeError`, one of another variable or context a `ValueError` |
| `with var.set(value):` | `With(lambda: var.set(value)).do(...)` | the token, to the body; the variable is reset when the body ends |
| `token.var`, `token.old_value`, `contextvars.Token.MISSING` | the same, `Contextvars.Token.MISSING` | attributes |
| `contextvars.copy_context()`, `contextvars.Context()` | `Contextvars.copy_context()`, `Contextvars.Context()` | a `Context`, the current one copied or an empty one |
| `ctx.run(f, *args)` | `ctx.run(lambda: ..., *args)` | what the block answers; what it sets stays in `ctx` |
| `ctx[var]`, `ctx.get(var, default)`, `var in ctx`, `len(ctx)`, `ctx.keys()`, `ctx.values()`, `ctx.items()`, `iter(ctx)`, `ctx.copy()` | `ctx.at(var)`, `ctx.get(var, default)`, `ctx.includes(var)`, `ctx.len()`, `ctx.keys()`, and so on | the values, and lists for `keys`, `values` and `items`; `do`, `map` and the rest walk the variables |

A context lists only the variables the program built: the ones `decimal` and `asyncio` keep travel with it but are not shown. `Async.create_task` takes no `context`: each task runs in a copy of the context it is started from.

### `Netrc`

Python's `netrc` module, as a class with no instances ([ADR 182](doc/adr/0182-netrc-is-an-injected-class-mirroring-the-netrc-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `netrc.netrc(file=None)` | `Netrc.netrc(...)`; `file` a `str` or a `Path`, `~/.netrc` when none | a `netrc` |
| `n.authenticators(host)` | the same; `host` a `str` | a `(login, account, password)` tuple, the `default` entry's, or `None` |
| `n.hosts`, `n.macros` | the same, assignable | a `dict` of tuples; a `dict` of `list`s of lines |
| `repr(n)` | `n.print()` | the entries in a `.netrc` file's format |
| `netrc.NetrcParseError` | `Netrc.NetrcParseError` | `msg`, `filename`, `lineno` |

The disk is reached with no sandbox, as `Path` reaches it, and `~/.netrc` is checked for its owner and permissions as Python checks it. A wrong kind is refused in POOP's words: `Netrc.netrc(5)` answers `#netrc expects a str or a path, got an int`.

### `Zstd`

Python's `compression.zstd` module, as a class with no instances ([ADR 179](doc/adr/0179-zstd-is-an-injected-class-mirroring-the-compression-zstd-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `zstd.compress(data, level=None, options=None, zstd_dict=None)` | `Zstd.compress(...)`, with the same parameters | a `bytes` |
| `zstd.decompress(data, zstd_dict=None, options=None)` | `Zstd.decompress(...)`, with the same parameters | a `bytes` |
| `zstd.open(file, /, mode="rb", *, level, options, zstd_dict, encoding, errors, newline)` | `Zstd.open(...)`, with the same parameters | a `File`, binary unless `mode` holds `t` |
| `zstd.train_dict(samples, dict_size)`, `zstd.finalize_dict(zstd_dict, /, samples, dict_size, level)` | `Zstd.train_dict(...)`, `Zstd.finalize_dict(...)` | a `ZstdDict` |
| `zstd.get_frame_info(frame_buffer)`, `zstd.get_frame_size(frame_buffer)` | `Zstd.get_frame_info(...)`, `Zstd.get_frame_size(...)` | a `FrameInfo` with the attributes `decompressed_size` (an `int` or `None`) and `dictionary_id`; an `int` |
| `zstd.ZstdCompressor(level=None, options=None, zstd_dict=None)` | `Zstd.ZstdCompressor(...)` | a `ZstdCompressor`, answering `compress(data, mode=CONTINUE)`, `flush(mode=FLUSH_FRAME)`, `set_pledged_input_size(size)`, the attribute `last_mode` and the constants `CONTINUE`, `FLUSH_BLOCK` and `FLUSH_FRAME` |
| `zstd.ZstdDecompressor(zstd_dict=None, options=None)` | `Zstd.ZstdDecompressor(...)` | a `ZstdDecompressor`, answering `decompress(data, max_length=-1)` and the attributes `eof`, `unused_data` and `needs_input` |
| `zstd.ZstdDict(dict_content, /, *, is_raw=False)` | `Zstd.ZstdDict(...)` | a `ZstdDict`, with the attributes `dict_content`, `dict_id`, `as_digested_dict`, `as_undigested_dict` and `as_prefix` |
| `zstd.CompressionParameter`, `DecompressionParameter`, `Strategy` | `Zstd.CompressionParameter`, and so on | `IntEnum`s; a parameter answers `bounds()` with a `(lower, upper)` tuple |
| `zstd.COMPRESSION_LEVEL_DEFAULT`, `zstd_version`, `zstd_version_info` | `Zstd.COMPRESSION_LEVEL_DEFAULT`, and so on | an `int`, a `str`, a `tuple` |
| `zstd.ZstdError` | `Zstd.ZstdError` | the class of zstd's failures, an `Exception` |

`options` is a `dict` from a `CompressionParameter` or a `DecompressionParameter` (or its `int`) to an `int`, as in Python: `{Zstd.CompressionParameter.strategy: Zstd.Strategy.fast}`. `zstd_dict` is a `ZstdDict` or one of its three `as_*` pairs. `file` is a `str`, a `Path` or a `File` already open; the file is read and written with no sandbox, as `Path`'s are. `ZstdFile` has no POOP form of its own: `open` answers its instances as a `File`. A wrong kind is refused in POOP's words: `Zstd.compress("x")` answers `#compress expects bytes, got a str`. A stream zstd cannot read keeps its sentence: `Zstd.decompress(b"nope")` is `ZstdError: Unable to decompress Zstandard data: Unknown frame descriptor`.

### `Errno`

Python's `errno` module, as a class with no instances ([ADR 185](doc/adr/0185-errno-is-an-injected-class-mirroring-the-errno-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `errno.ENOENT`, `errno.EACCES`, and every other code | `Errno.ENOENT`, and so on | an `int` |
| `errno.errorcode` | `Errno.errorcode` | a `dict` from `int` to `str` |

The codes are read from the system the program runs on, so a code that system lacks is a name `Errno` does not understand, as it is a name `errno` lacks.

### `Keyword`

Python's `keyword` module, as a class with no instances ([ADR 187](doc/adr/0187-keyword-is-an-injected-class-mirroring-the-keyword-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `keyword.iskeyword(s)`, `keyword.issoftkeyword(s)` | `Keyword.iskeyword(s)`, `Keyword.issoftkeyword(s)`; `s` a `str` | a `bool` |
| `keyword.kwlist`, `keyword.softkwlist` | `Keyword.kwlist`, `Keyword.softkwlist` | a `list` of `str`s |

The lists are those of Python 3.15, the grammar POOP reads. A word that is not a `str` is refused in POOP's words: `Keyword.iskeyword(5)` answers `#iskeyword expects a str, got an int`.

### `Ipaddress`

Python's `ipaddress` module, as a class with no instances ([ADR 178](doc/adr/0178-ipaddress-is-an-injected-class-mirroring-the-ipaddress-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `ipaddress.ip_address(a)`, `ip_network(a, strict=True)`, `ip_interface(a)` | `Ipaddress.ip_address(a)`, and so on; `a` a `str`, an `int`, a `bytes` or a `tuple` | an address, a network or an interface |
| `IPv4Address(a)`, `IPv6Address(a)`, `IPv4Network(a, strict=True)`, `IPv6Network`, `IPv4Interface(a)`, `IPv6Interface` | `Ipaddress.IPv4Address(a)`, and so on | the same |
| `addr.version`, `addr.packed`, `addr.is_private`, `addr.exploded`, `addr.reverse_pointer`, `addr.ipv4_mapped`, ... | the same | attributes |
| `addr + 1`, `addr - 1` (not `1 + addr`, as in Python), `int(addr)`, `a < b`, `a == b`, `format(addr, "b")` | the same; `addr.format("b")` | an address; an `int`; a `bool`; a `str` |
| `net.network_address`, `broadcast_address`, `netmask`, `hostmask`, `prefixlen`, `num_addresses`, `with_prefixlen`, ... | the same | attributes |
| `for a in net`, `a in net`, `net[i]` | `net.do(lambda a: ...)`, `net.includes(a)`, `net.at(i)` | `None`; a `bool`; an address |
| `net.hosts()`, `net.subnets(prefixlen_diff=1, new_prefix=None)`, `net.address_exclude(other)` | the same | an iterator |
| `net.supernet(...)`, `net.overlaps(o)`, `net.subnet_of(o)`, `net.supernet_of(o)`, `net.compare_networks(o)` | the same | a network; a `bool`; an `int` |
| `iface.ip`, `iface.network`, `iface.with_prefixlen`, ... | the same | attributes |
| `summarize_address_range(first, last)`, `collapse_addresses(addresses)` | the same | an iterator of networks |
| `v4_int_to_packed(n)`, `v6_int_to_packed(n)`, `get_mixed_type_key(obj)` | the same | a `bytes`; a `tuple` |
| `AddressValueError`, `NetmaskValueError`, `IPV4LENGTH`, `IPV6LENGTH` | `Ipaddress.AddressValueError`, and so on | `ValueError`s; `32` and `128` |

A wrong kind is refused in POOP's words: `net.includes("10.0.0.1")` answers `#includes's address must be an address or a network, got a str`. `IPv4Interface.ipv6_mapped` has no POOP form.

### `Sched`

Python's `sched` module, as a class with no instances ([ADR 180](doc/adr/0180-sched-is-an-injected-class-mirroring-the-sched-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `sched.scheduler(timefunc=time.monotonic, delayfunc=time.sleep)` | `Sched.scheduler()`, `Sched.scheduler(lambda: …, lambda seconds: …)` | a `scheduler` |
| `s.enter(delay, priority, action, argument=(), kwargs={})`, `s.enterabs(time, …)` | the same; `action` a block | a `Sched.Event` |
| `s.cancel(event)` | the same | `None` |
| `s.empty()` | the same | a `bool` |
| `s.run(blocking=True)` | the same | `None`; without blocking, the wait until the next event, or `None` |
| `s.queue`, `s.timefunc`, `s.delayfunc` | the same | a `list` of events in run order; the clock and the wait, as blocks |
| `sched.Event(time, priority, sequence, action, argument, kwargs)` | `Sched.Event(...)` | a `tuple`; `time`, `priority`, `sequence`, `action`, `argument` and `kwargs` are attributes |

A time, a delay or a priority that is not a number is refused in POOP's words, as is a clock that answers something else: `#enter's delay must be a number, got a str`. Cancelling an event that has run or was cancelled is `ValueError: #cancel's event is not in the queue`. An error in an action reaches the program from `run`, and the event is gone from the queue, as in Python.

### `Mailbox`

Python's `mailbox` module, as a class with no instances holding its types ([ADR 183](doc/adr/0183-mailbox-is-an-injected-class-mirroring-the-mailbox-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `mailbox.mbox(path, factory=None, create=True)`, `Maildir`, `MH`, `MMDF` | `Mailbox.mbox("inbox")`, and so on; `path` a `str` or a `Path`, `factory` one of `Mailbox`'s message types or a subclass of one | a mailbox; `With` closes it |
| `box.add(message)`, `box[key] = message`, `box.remove(key)`, `box.discard(key)` | `box.add(message)`, `box.at_put(key, message)`, the same; `message` an `Email` message, a `str` or a `bytes` | the key; the message; `None` |
| `box[key]`, `box.get_message(key)`, `box.get_string(key)`, `box.get_bytes(key)` | `box.at(key)`, the same; `from_=True` on `mbox` and `MMDF` | a message; a `str`; a `bytes` |
| `key in box`, `len(box)`, `box.get(key, default)`, `box.pop(key, default)`, `box.popitem()` | `box.includes(key)`, `box.len()`, the same | a `bool`; an `int`; a message or the default; a `(key, message)` tuple |
| `box.keys()`, `box.values()`, `box.items()`, `iterkeys()`, `itervalues()`, `iteritems()`, `for m in box:` | the same; `box.do(lambda m: ...)` | a `list`; an iterator |
| `box.clear()`, `box.update(arg)`, `box.flush()`, `box.lock()`, `box.unlock()`, `box.close()` | the same; `arg` a mailbox, a `dict` or pairs | `None` |
| `list_folders()`, `get_folder(name)`, `add_folder(name)`, `remove_folder(name)` | the same, on `Maildir` and `MH` | a `list`; a mailbox; `None` |
| `md.get_flags(key)`, `set_flags`, `add_flag`, `remove_flag`, `get_info`, `set_info`, `clean()` | the same, on `Maildir` | a `str`; `None` |
| `mh.get_sequences()`, `set_sequences(d)`, `pack()` | the same, on `MH` | a `dict`; `None` |
| `mailbox.Message(message=None)`, `MaildirMessage`, `mboxMessage`, `MHMessage`, `MMDFMessage` | `Mailbox.Message(text)`, and so on | an `Email` message |
| `get_flags()`, `set_flags`, `add_flag`, `remove_flag`; `get_from()`, `set_from(from_, time_=None)` | the same; `time_` a time tuple or `True` | a `str`; `None` |
| `get_subdir()`, `set_subdir`, `get_date()`, `set_date`, `get_info()`, `set_info` | the same, on a `MaildirMessage` | a `str`; a `float`; `None` |
| `get_sequences()`, `set_sequences`, `add_sequence`, `remove_sequence` | the same, on an `MHMessage` | a `list`; `None` |
| `Error`, `NoSuchMailboxError`, `NotEmptyError`, `ExternalClashError`, `FormatError` | `Mailbox.Error`, and so on | the exceptions |

A key is an `int`, but a `Maildir`'s is a `str`; a missing one is a `KeyError`, `mbox has no key 9`. A message read from a mailbox is a copy, written back with `at_put`. `Mailbox.Mailbox` is the base type, with no constructor. `Babyl` and `BabylMessage`, which Python 3.15 cannot read back, `get_file`, a block as `factory`, a file as a message and `Maildir.colon` have no POOP form.

### `Wave`

Python's `wave` module, as a class with no instances ([ADR 181](doc/adr/0181-wave-is-an-injected-class-mirroring-the-wave-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `wave.open(f, mode=None)` | `Wave.open(f, mode)` | a `Wave_read` for `r` or `rb`, a `Wave_write` for `w` or `wb` |
| `wave.Wave_read(f)`, `wave.Wave_write(f)` | `Wave.Wave_read(f)`, `Wave.Wave_write(f)` | a reader, a writer |
| `r.getnchannels()`, `getsampwidth()`, `getframerate()`, `getnframes()`, `getformat()`, `tell()` | the same, on a reader or a writer | an `int` |
| `r.getcomptype()`, `getcompname()` | the same | a `str` |
| `r.getparams()` | the same | a named tuple: `nchannels`, `sampwidth`, `framerate`, `nframes`, `comptype`, `compname` |
| `r.readframes(n)`, `r.setpos(pos)`, `r.rewind()` | the same, on a reader | a `bytes`; `None` |
| `w.setnchannels(n)`, `setsampwidth(n)`, `setframerate(n)`, `setnframes(n)`, `setcomptype(type, name)`, `setformat(f)`, `setparams(t)` | the same, on a writer | `None` |
| `w.writeframes(data)`, `w.writeframesraw(data)` | the same, on a writer | `None` |
| `close()`, `with` | `close()`, `With` | `None` |
| `wave.Error`, `WAVE_FORMAT_PCM`, `WAVE_FORMAT_IEEE_FLOAT`, `WAVE_FORMAT_EXTENSIBLE` | `Wave.Error`, and so on | the mirror; an `int` |

`f` is a `str`, a `Path` or a `File` opened as bytes, `Io.BytesIO` included; the file is read and written with no sandbox, as `Path`'s are. `getfp` and `initfp` have no POOP form. A wrong kind is refused in POOP's words: `Wave.open(5)` answers `#open expects a str, a path or a file opened as bytes, got an int`. A file `wave` cannot read keeps its sentence: `Wave.open(Io.BytesIO(b"0" * 12))` is `Wave.Error: file does not start with RIFF id`.

### `Platform`

Python's `platform` module, as a class with no instances ([ADR 186](doc/adr/0186-platform-is-an-injected-class-mirroring-the-platform-module.md), [ADR 226](doc/adr/0226-platform-reads-a-binary-s-architecture-and-libc.md)).

| Python | POOP | Answers |
|---|---|---|
| `platform.system()`, `node()`, `release()`, `version()`, `machine()`, `processor()` | `Platform.system()`, and so on | a `str` |
| `platform.uname()` | `Platform.uname()` | a named tuple: `system`, `node`, `release`, `version`, `machine`, `processor` |
| `platform.platform(aliased=False, terse=False)` | `Platform.platform()`, and so on | a `str` |
| `platform.python_version()`, `python_implementation()`, `python_compiler()`, `python_branch()`, `python_revision()` | `Platform.python_version()`, and so on | a `str` |
| `platform.python_version_tuple()`, `python_build()` | the same | a `tuple` of `str`s |
| `platform.freedesktop_os_release()` | the same | a `dict`, the program's own copy |
| `platform.invalidate_caches()` | the same | `None` |
| `platform.architecture(executable=sys.executable, bits='', linkage='')` | `Platform.architecture(...)`; `executable` a `str` or a `Path`, the interpreter's when none | a `tuple` of two `str`s |
| `platform.libc_ver(executable=None, lib='', version='', chunksize=16384)` | `Platform.libc_ver(...)`, the same | a `tuple` of two `str`s |

The queries of one other system (`win32_ver`, `win32_edition`, `win32_is_iot`, `mac_ver`, `ios_ver`, `android_ver`) and `system_alias` are not mirrored. A missing os-release file is `platform`'s own `OSError`, caught as `except_(OSError, ...)`. A wrong kind is refused in POOP's words: `Platform.platform("yes")` answers `#platform's aliased must be a bool, got a str`.

### `Traceback`

Python's `traceback` module, in part, as a class with no instances ([ADR 190](doc/adr/0190-traceback-is-an-injected-class-formatting-a-caught-error.md)).

| Python | POOP | Answers |
|---|---|---|
| `traceback.format_exception(exc, limit=None, chain=True)` | `Traceback.format_exception(e, limit=None, chain=True)`; `limit` and `chain` by keyword | a `list` of `str`s, one line to an item |
| `traceback.format_exc(limit=None, chain=True)` | the same | a `str` |
| `traceback.print_exc(limit=None, file=None, chain=True)` | the same; `file` a `File` opened as text | `None`, after writing to standard error or `file` |

The frames are the program's own, laid out as the uncaught report lays them out: a block's frame is `<block>`, the failing send is underlined, and the chain comes first. Outside a handler, `format_exc` answers `NoneType: None`. The names that hand out frames or stacks, `extract_tb`, `extract_stack`, `walk_tb`, `walk_stack`, `format_tb`, `format_stack`, `print_tb`, `print_stack`, `format_list`, `print_list`, `clear_frames`, `FrameSummary`, `StackSummary` and `TracebackException`, and `print_exception`, `format_exception_only` and `print_last`, are not mirrored. A wrong kind is refused in POOP's words: `Traceback.format_exception(5)` answers `#format_exception's exc must be an error, got an int`.

### `Ssl`

Python's `ssl` module, cut down to its contexts, as a class with no instances ([ADR 193](doc/adr/0193-ssl-is-an-injected-class-mirroring-the-verifying-part-of-ssl.md)). A context is configured as Python's is ([ADR 220](doc/adr/0220-an-ssl-context-is-configured-as-python-s-is.md)).

| Python | POOP | Answers |
|---|---|---|
| `ssl.create_default_context(purpose=Purpose.SERVER_AUTH, *, cafile, capath, cadata)` | `Ssl.create_default_context(...)`, with the same parameters | an `SSLContext` |
| `ssl.SSLContext(protocol)` | `Ssl.SSLContext(Ssl.PROTOCOL_TLS_CLIENT)`, or any other `Ssl.PROTOCOL_` constant; left out, `PROTOCOL_TLS`, with Python's `DeprecationWarning` | an `SSLContext` |
| `c.load_verify_locations(cafile, capath, cadata)`, `c.load_cert_chain(certfile, keyfile, password)`, `c.load_default_certs(purpose)`, `c.set_default_verify_paths()` | the same | `None` |
| `c.set_ciphers(s)`, `c.set_alpn_protocols(names)` | the same | `None` |
| `c.get_ciphers()`, `c.get_ca_certs(binary_form=False)`, `c.cert_store_stats()` | the same | a `list` of `dict`s; a `dict` |
| `c.protocol`, `c.security_level` | the same | read-only attributes |
| `c.check_hostname`, `c.verify_mode`, `c.minimum_version`, `c.maximum_version` | the same, assigned a `bool` or a member of `Ssl.VerifyMode` or `Ssl.TLSVersion` | attributes; `verify_mode = Ssl.CERT_NONE` while `check_hostname` is true is `ssl`'s `ValueError`, as in Python |
| `ssl.get_default_verify_paths()` | the same | a named tuple, as Python's |
| `ssl.DER_cert_to_PEM_cert(der)`, `ssl.PEM_cert_to_DER_cert(pem)` | the same | a `str`; a `bytes` |
| `ssl.Purpose`, `VerifyMode`, `TLSVersion`, `CERT_NONE`, `CERT_OPTIONAL`, `CERT_REQUIRED`, `PROTOCOL_TLS`, `PROTOCOL_SSLv23`, `PROTOCOL_TLSv1`, `PROTOCOL_TLSv1_1`, `PROTOCOL_TLSv1_2`, `PROTOCOL_TLS_CLIENT`, `PROTOCOL_TLS_SERVER` | `Ssl.Purpose`, and so on | enums and their members; `TLSVersion` holds every member Python's does, `SSLv3`, `TLSv1` and `TLSv1_1` included |
| `ssl.SSLError`, `SSLCertVerificationError`, `CertificateError`, `SSLZeroReturnError`, `SSLWantReadError`, `SSLWantWriteError`, `SSLSyscallError`, `SSLEOFError` | `Ssl.SSLError`, and so on | the mirrors, under `OSError` |
| `ssl.HAS_SNI`, `HAS_ALPN`, `HAS_TLSv1_3`, `OPENSSL_VERSION`, `OPENSSL_VERSION_NUMBER`, `OPENSSL_VERSION_INFO`, `PEM_HEADER`, `PEM_FOOTER` | `Ssl.HAS_SNI`, and so on | a `bool`, a `str`, an `int`, a `tuple` |

A file is a `str` or a `Path`, `cadata` a `str` of PEM or a `bytes` of DER, and a `password` a `str` or a `bytes`, never a block. `wrap_socket`, `wrap_bio`, `SSLSocket`, `SSLObject`, `MemoryBIO`, `_create_unverified_context`, `Options`, `VerifyFlags`, sessions, `keylog_filename` and the callbacks have no POOP form. `SSLCertVerificationError` is not a `ValueError`. A deprecated protocol or version warns as Python's does, with `ssl`'s `DeprecationWarning`. A wrong kind is refused in POOP's words: `Ssl.SSLContext(16)` answers `#SSLContext's protocol must be one of the Ssl.PROTOCOL_ constants, got an int — as in Ssl.SSLContext(Ssl.PROTOCOL_TLS_CLIENT)`.

### `Warnings`

Python's `warnings` module, as a class with no instances ([ADR 191](doc/adr/0191-warnings-is-an-injected-class-mirroring-the-warnings-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `warnings.warn(message, category=None, stacklevel=1, source=None)` | the same; `message` a `str` or a `Warning` | `None` |
| `warnings.filterwarnings(action, message="", category=Warning, module="", lineno=0, append=False)` | the same | `None` |
| `warnings.simplefilter(action, category=Warning, lineno=0, append=False)` | the same | `None` |
| `warnings.resetwarnings()` | the same | `None` |
| `warnings.catch_warnings(*, record=False, action=None, category=Warning, lineno=0, append=False)` | the same, entered with `With` | to the body, `None`, or with `record=True` a `list` of the warnings raised inside |
| `WarningMessage.message`, `category`, `filename`, `lineno`, `line` | the same attributes | the warning, its class, a `str`, an `int`, a `str` or `None` |

`Warning`, `UserWarning`, `DeprecationWarning`, `PendingDeprecationWarning`, `SyntaxWarning`, `RuntimeWarning`, `FutureWarning`, `ImportWarning`, `UnicodeWarning`, `BytesWarning`, `ResourceWarning` and `EncodingWarning` are builtin names, as `ValueError` is. `showwarning` and `formatwarning`, hooks a program replaces by assigning to the module, `warn_explicit`, which takes a module's registry by hand, and `catch_warnings`'s `module` are not mirrored. `Warnings.deprecated(message, category=DeprecationWarning, stacklevel=1)` answers a block: sent a block or a method, it answers one that warns at the caller's line and then runs it, as `fn = Warnings.deprecated("use g")(lambda: ...)` ([ADR 208](doc/adr/0208-a-decorator-a-mirror-holds-answers-a-block-a-program-sends-the-target.md)). A wrong kind is refused in POOP's words: `Warnings.warn("x", ValueError)` answers `#warn's category must be a Warning class, got the class ValueError`.

### `Timeit`

Python's `timeit` module, as a class with no instances ([ADR 192](doc/adr/0192-timeit-is-an-injected-class-mirroring-the-timeit-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `timeit.timeit(stmt="pass", setup="pass", timer=default_timer, number=1000000, globals=None)` | `Timeit.timeit(lambda: …, number=…)`; `stmt` and `setup` blocks, `timer` a block answering a number | a `float` |
| `timeit.repeat(stmt, setup, timer, repeat=5, number=1000000, globals=None)` | `Timeit.repeat(lambda: …, repeat=…, number=…)` | a `list` of `float`s |
| `timeit.Timer(stmt, setup, timer, globals)` | `Timeit.Timer(lambda: …)` | a `Timer` |
| `t.timeit(number)`, `t.repeat(repeat, number)` | the same | a `float`; a `list` of `float`s |
| `t.autorange(callback=None, target_time=0.2)` | the same; `callback` a block of two parameters | a `tuple`: the number and the time taken |
| `timeit.default_timer()` | `Timeit.default_timer()` | a `float`, from `Time.perf_counter` |

A string as `stmt` or `setup` is refused, since running it would be `exec`, and `globals` must be none: `#timeit's globals must be none — a block already sees its names`. `print_exc` and the command line have no POOP form: an error in the block reaches the program from `timeit` or `repeat`, caught with `Try`. A wrong kind is refused in POOP's words: `Timeit.timeit(lambda: 0, number="many")` answers `#timeit's number must be an int, got a str`.

### `Subprocess`

Python's `subprocess` module, as a class with no instances ([ADR 194](doc/adr/0194-subprocess-runs-other-programs-from-a-list-of-words.md), [ADR 222](doc/adr/0222-subprocess-runs-a-command-line-a-shell-and-popen.md)).

| Python | POOP | Answers |
|---|---|---|
| `subprocess.run(*popenargs, input=None, capture_output=False, timeout=None, check=False, **kwargs)` | `Subprocess.run(...)`, the same | a `CompletedProcess` |
| `subprocess.call(*popenargs, timeout=None, **kwargs)`, `check_call(...)` | `Subprocess.call(...)`, `Subprocess.check_call(...)` | an `int`, the exit status; `check_call` raises `CalledProcessError` on a status other than 0 |
| `subprocess.check_output(*popenargs, input=None, timeout=None, **kwargs)` | `Subprocess.check_output(...)`, the same | `bytes`, or a `str` in text mode |
| `subprocess.getoutput(cmd, *, encoding=None, errors=None)`, `getstatusoutput(...)` | `Subprocess.getoutput(...)`, `Subprocess.getstatusoutput(...)` | a `str`; a `tuple` of the status and the `str` |
| `subprocess.Popen(args, bufsize=-1, executable=None, stdin=None, stdout=None, stderr=None, ...)` | `Subprocess.Popen(...)`, the same parameters | a `Popen`: `args`, `pid`, `returncode`, `stdin`, `stdout`, `stderr` (`File`s or none), `poll()`, `wait(timeout)`, `communicate(input, timeout)`, `send_signal(sig)`, `terminate()`, `kill()`; a context manager for `With` |
| `subprocess.PIPE`, `STDOUT`, `DEVNULL` | `Subprocess.PIPE`, and so on | the `int`s `-1`, `-2` and `-3` |
| `subprocess.CompletedProcess(args, returncode, stdout=None, stderr=None)` | `Subprocess.CompletedProcess(...)` | its `args`, `returncode`, `stdout` and `stderr` as attributes, and `check_returncode()` |
| `subprocess.SubprocessError`, `CalledProcessError`, `TimeoutExpired` | `Subprocess.SubprocessError`, and so on | exceptions with `returncode`, `cmd`, `output`, `stdout`, `stderr` and `timeout` as attributes, which a program builds as Python's: `Subprocess.CalledProcessError(3, cmd)` |

`args` is a `str`, a `Path`, or a `list` or `tuple` of them, the program first, as in Python: without `shell` a lone `str` is a program's name, and with `shell=True` it is a line `/bin/sh` reads. A stream argument is `Subprocess.PIPE`, `STDOUT`, `DEVNULL`, a file descriptor, a `File`, any object that answers `fileno`, or none, and `preexec_fn` is a block. A program that is not found is `FileNotFoundError`. A wrong kind is refused in POOP's words: `Subprocess.Popen(["ls"], stdout="x")` answers `#Popen's stdout must be none, an int or a file, got a str`.

### `Os`

Python's `os` module, as a class with no instances ([ADR 195](doc/adr/0195-os-is-an-injected-class-mirroring-files-directories-and-the-environment.md), [ADR 223](doc/adr/0223-os-starts-replaces-signals-and-waits-for-processes.md), [ADR 248](doc/adr/0248-os-mirrors-the-rest-of-python-s-os-through-one-bridge.md)).

| Python | POOP | Answers |
|---|---|---|
| `os.getcwd()` | `Os.getcwd()` | a `str` |
| `os.listdir(path=".")` | `Os.listdir(path=".")`; `path` may be a descriptor | a `list` of `str`s |
| `os.mkdir(path, mode=0o777, *, dir_fd=None)` | `Os.mkdir(path, mode=0o777, dir_fd=None)` | none |
| `os.remove(path, *, dir_fd=None)`, `os.rename(src, dst, *, src_dir_fd=None, dst_dir_fd=None)` | `Os.remove(...)`, `Os.rename(...)`, the same | none |
| `os.environ[key]`, `os.environ[key] = value` | `Os.environ.at(key)`, `Os.environ.at_put(key, value)` | a `str` |
| `os.environ.get`, `setdefault`, `pop`, `popitem`, `clear`, `update`, `keys`, `values`, `items`, `copy`, `len(os.environ)`, `key in os.environ`, `sorted(os.environ)` | `Os.environ.get`, and so on, `Os.environ.len()`, `Os.environ.includes(key)`, `Os.environ.sorted()` | `keys`, `values` and `items` answer `list`s, `copy` a `dict` |
| `os.path.join`, `split`, `splitext`, `basename`, `dirname`, `exists`, `isdir`, `getsize`, and the rest of `os.path` | `Os.path.join`, and so on | `str`s, `tuple`s of `str`s, `bool`s or numbers, as `os.path` answers; `bytes` for a `bytes` path |
| `os.getpid()`, `os.getppid()` | `Os.getpid()`, `Os.getppid()` | an `int` |
| `os.system(command)` | `Os.system(command)` | an `int`, the wait status |
| `os.popen(cmd, mode="r", buffering=-1)` | `Os.popen(...)`, the same | a `File` whose `close` answers the wait status, or none for 0 |
| `os.fork()`, `os.abort()` | `Os.fork()`, `Os.abort()` | the child's pid in the parent, 0 in the child |
| `os.execv(path, args)`, `execve`, `execvp`, `execvpe`, `execl`, `execle`, `execlp`, `execlpe` | `Os.execv(...)`, and so on | nothing: the program replaces the process |
| `os.spawnv(mode, file, args)`, `spawnve`, `spawnvp`, `spawnvpe`, `spawnl`, `spawnle`, `spawnlp`, `spawnlpe`; `os.P_WAIT`, `P_NOWAIT`, `P_NOWAITO` | `Os.spawnv(...)`, and so on; `Os.P_WAIT`, and so on | the exit status with `P_WAIT`, the pid with `P_NOWAIT` |
| `os.kill(pid, sig)`, `os.killpg(pgid, sig)` | `Os.kill(...)`, `Os.killpg(...)` | none |
| `os.wait()`, `os.waitpid(pid, options)`; `os.WNOHANG`, `WUNTRACED`, `WCONTINUED` | `Os.wait()`, `Os.waitpid(...)`; `Os.WNOHANG`, and so on | a `tuple` of the pid and the wait status |
| `os.WIFEXITED(status)`, `WEXITSTATUS`, `WIFSIGNALED`, `WTERMSIG`, `WIFSTOPPED`, `WSTOPSIG`, `WCOREDUMP`, `WIFCONTINUED`, `waitstatus_to_exitcode` | `Os.WIFEXITED(status)`, and so on | a `bool` or an `int` |
| `os.open(path, flags, mode=0o777, *, dir_fd=None)`, `os.close(fd)`, `os.read(fd, n)`, `os.write(fd, data)`, `os.pipe()`; `os.O_RDONLY`, `O_WRONLY`, `O_RDWR`, `O_APPEND`, `O_CREAT`, `O_EXCL`, `O_TRUNC`, `O_NONBLOCK`, `O_CLOEXEC`, `O_NOCTTY`, `O_SYNC` | `Os.open(...)`, and so on | a descriptor, an `int`; `read` answers `bytes`, `pipe` a `tuple` of two descriptors |
| `os.fdopen(fd, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True)` | `Os.fdopen(...)`, the same | a `File` |
| `os.getenv(key, default=None)`, `putenv`, `unsetenv`, `makedirs`, `removedirs`, `rmdir`, `unlink`, `replace`, `renames`, `chdir`, `chmod`, `chown`, `symlink`, `link`, `readlink`, `truncate`, `utime`, `access`, `umask`, `uname`, `urandom`, `cpu_count`, `dup`, `dup2`, `lseek`, `fsync`, `posix_spawn`, `wait3`, `wait4`, `waitid`, the uid and gid calls, the `sched_*` calls, `process_cpu_count` and every other function of `os.__all__` | `Os.getenv(...)`, and so on, with Python's parameters | what Python's answers, as POOP's values |
| `os.supports_dir_fd`, `supports_effective_ids`, `supports_fd`, `supports_follow_symlinks` | `Os.supports_fd`, and so on | a `set` of `Os`'s own blocks: `Os.supports_fd.includes(Os.stat)` |
| `os.stat(path)`, `lstat`, `fstat`, `statvfs`, `times()`, `uname()`, `get_terminal_size()`; `os.stat_result`, `uname_result`, `terminal_size`, `times_result`, `statvfs_result`, `waitid_result`, `sched_param` | `Os.stat(path)`, and so on; `Os.stat_result`, and so on | a `tuple` whose fields read by name: `Os.stat("a.txt").st_size` |
| `os.scandir(path=".")` | `Os.scandir(...)`, closed by `close` or `With` | an iterator of `DirEntry`s, which answer `name`, `path`, `inode`, `is_dir`, `is_file`, `is_symlink`, `is_junction` and `stat`, and go wherever a path goes |
| `os.walk(top, topdown=True, onerror=None, followlinks=False)`, `os.fwalk(...)` | `Os.walk(...)`, `Os.fwalk(...)` | an iterator of `(dirpath, dirnames, filenames)` tuples; what the program removes from `dirnames` is not walked |
| `os.environb`, `os.error`, `os.sep`, `os.linesep`, `os.devnull`, `os.SEEK_SET` and every other constant of `os.__all__` | `Os.environb`, `Os.error`, `Os.sep`, and so on | Python's values; `environb` is the environment with `bytes` keys and values; `error` is `OSError` |
| `os.name` | `Os.name` | `"posix"` or `"nt"`; `Os.name()` answers `"Os"`, as every class answers its name |

A path is a `str`, a `bytes` or a `Path`, and a `bytes` path answers `bytes`, as `Os.listdir(b".")` answers `[b'a.txt']` ([ADR 253](doc/adr/0253-os-and-shutil-take-a-bytes-path.md)). A failure is `OSError`'s mirror, as in `No such file or directory: 'notes.txt'`, and a missing variable is `KeyError`, as in `Os.environ has no key 'HOME'`. The environment's keys and values are `str`s: `Os.environ.at_put("X", 1)` answers `#at_put's value must be a str, got an int`. A program, its arguments and its environment are `str`s or `Path`s: `Os.execv("/bin/true", "true")` answers `#execv's args must be a list of strs, got a str`. POOP flushes what the program printed before `Os.fork`, `Os.system`, `Os.popen` or an `exec*` or `spawn*` call, so it is printed once and before the child's output. A function from the last rows takes what Python's takes and refuses another kind in POOP's words, naming the message and the kinds it was sent: `Os.chmod(".", "x")` answers `#chmod cannot take a str and a str`. A block it is handed, such as `walk`'s `onerror`, receives POOP's values. `os._exit` and `os._clearenv` are `_private` names, which no program sends; a forked child that must not run the rest of the program replaces itself with an `exec*` call. `Os.path`'s `exists`, `isfile`, `isdir`, `samefile`, `getsize` and the three times take a descriptor in place of a path ([ADR 355](doc/adr/0355-a-descriptor-goes-where-python-takes-one.md)). `os.path`'s deprecated `commonprefix`, and `realpath`'s `ALLOW_MISSING` and `ALL_BUT_LAST`, are not mirrored.

### `Unittest`

Python's `unittest` module, as a class with no instances, in part ([ADR 196](doc/adr/0196-unittest-runs-a-program-s-test-cases.md)).

| Python | POOP | Answers |
|---|---|---|
| `class T(unittest.TestCase)`, `T(methodName="runTest")` | `class T(Unittest.TestCase)`, the same | a test case, made for the test it names; each method whose name begins with `test` is a test, one of a plain class among the bases too |
| `setUp()`, `tearDown()` | the same | run around each test, on a fresh instance |
| `id()`, `shortDescription()`, `countTestCases()`, `failureException` | the same, overridden in a subclass too | the verbose report shows `shortDescription`, by default the first line of the test's docstring; `failureException` is the class an assert raises |
| `assertEqual(first, second, msg=None)` and the other asserts | the same | none, or `AssertionError` with CPython's sentence |
| `assertRaises(exc, callable, *args, **kwargs)` | `self.assertRaises(exc, lambda: …)` | the error the block raised, as a `Try` handler is handed it |
| `assertRaisesRegex(exc, regex, callable, *args, **kwargs)` | `self.assertRaisesRegex(exc, "…", lambda: …)` | the same |
| `fail(msg=None)`, `skipTest(reason)` | the same | `AssertionError`; `Unittest.SkipTest` |
| `with self.subTest(msg, n=n): …` | `With(lambda: self.subTest(msg, n=n)).do(lambda _: …)` | a failure in the body is reported alone, under `msg` and `n`, and the test goes on ([ADR 324](doc/adr/0324-subtest-answers-a-manager-with-enters.md)) |
| `self.addCleanup(f, *args, **kwargs)` | `self.addCleanup(lambda: …)` | the block is sent after `tearDown`, the last added first |
| `class T(unittest.IsolatedAsyncioTestCase)`, `async def test_x(self)`, `asyncSetUp`, `asyncTearDown` | `class T(Unittest.IsolatedAsyncioTestCase)`, the same | each test has an event loop of its own, which the fixtures and the cleanups share ([ADR 347](doc/adr/0347-unittest-holds-isolatedasynciotestcase.md)) |
| `self.addAsyncCleanup(f, *args)`, `await self.enterAsyncContext(cm)` | `self.addAsyncCleanup(lambda: …)`, `self.enterAsyncContext(cm).await_()` | the coroutine the block answers is awaited after the test; what the manager gives |
| `maxDiff`, `longMessage` | the same, read off the case | `640` and `True` |
| `unittest.main(exit=True, verbosity=1, failfast=None)` | `Unittest.main(...)`, keywords only | ends the program with 0, 1 when a test failed, or 5 when none ran; with `exit=False`, a `TestProgram` whose `result` answers `testsRun`, `failures`, `errors`, `skipped` and `wasSuccessful()` |
| `unittest.SkipTest` | `Unittest.SkipTest` | an exception |
| `Mock(...)`, `MagicMock`, `NonCallableMock`, `NonCallableMagicMock`, `AsyncMock`, `ThreadingMock`, `PropertyMock` | `Unittest.mock.Mock(...)` and the others, with Python's arguments and messages | a mock, which answers every message with another and records it ([ADR 362](doc/adr/0362-unittest-holds-mock.md)) |
| `len(m)`, `m.__len__.return_value = 3` | `m.len()` is a mocked message; `Unittest.mock.MagicMock(**{"__len__.return_value": 3})` sets what a walk or an operator reads | the value set |
| `int(m)`, `float(m)`, `xs[m]`, `math.floor(m)`, `os.fspath(m)` | the same, `xs.at(m)`; a `MagicMock` is asked as a class of the program's is | `1`, `1.0`, the item at 1, and what `MagicMock(**{"__int__.return_value": 7})` sets |
| `create_autospec(Shop)`, `mock_open(read_data="…")`, `seal(m)` | `Unittest.mock.create_autospec(Shop)` and the others | a mock that checks its arguments; one that stands for `path.open`; none |
| `call(1, b=2)`, `ANY`, `DEFAULT`, `sentinel.found` | `Unittest.mock.call(1, b=2)` and the others | what a call is compared with |
| `with patch.object(Shop, "price") as price: …` | `With(lambda: Unittest.mock.patch.object(Shop, "price")).do(lambda price: …)` | the mock put in place, and taken out after the block ([ADR 363](doc/adr/0363-a-patch-replaces-a-message-of-a-mirrored-module.md)) |
| `@patch.object(Shop, "price")` over a test or a class of tests | `test_a = Unittest.mock.patch.object(Shop, "price")(test_a)` after the method | the test, run with the mock as its argument |
| `patch("app.fetch")`, `patch("os.getcwd")` | `Unittest.mock.patch("__main__.fetch")`, `Unittest.mock.patch("os.getcwd")` | a patch of what the text names in the program |
| `patch.multiple(...)`, `patch.dict(...)`, `patch.stopall()`, `p.start()`, `p.stop()` | the same, on `Unittest.mock.patch` | as in Python |

The asserts are `assertEqual`, `assertNotEqual`, `assertTrue`, `assertFalse`, `assertIs`, `assertIsNot`, `assertIsNone`, `assertIsNotNone`, `assertIn`, `assertNotIn`, `assertIsInstance`, `assertNotIsInstance`, `assertIsSubclass`, `assertNotIsSubclass`, `assertHasAttr`, `assertNotHasAttr`, `assertAlmostEqual`, `assertNotAlmostEqual`, `assertGreater`, `assertGreaterEqual`, `assertLess`, `assertLessEqual`, `assertCountEqual`, `assertSequenceEqual`, `assertListEqual`, `assertTupleEqual`, `assertSetEqual`, `assertDictEqual`, `assertMultiLineEqual`, `assertRegex`, `assertNotRegex`, `assertStartsWith`, `assertNotStartsWith`, `assertEndsWith` and `assertNotEndsWith`. `main` writes CPython's report to standard error, and names a test by its class alone: `test_sum (TestSum.test_sum)`. A wrong kind is refused in POOP's words: `self.assertEqual(1, 1, 5)` answers `#assertEqual's msg must be a str, got an int`. `Unittest.skip(reason)`, `skipIf(condition, reason)` and `skipUnless(condition, reason)` answer a block that marks the test or the `TestCase` class it is sent, and `Unittest.expectedFailure(test)` answers the test marked; the report reads `skipped 'reason'`, `expected failure` or `unexpected success`, as Python's does ([ADR 208](doc/adr/0208-a-decorator-a-mirror-holds-answers-a-block-a-program-sends-the-target.md)). A `@classmethod` `setUpClass` and `tearDownClass` run once around a class's tests, and blocks bound to `setUpModule` and `tearDownModule` at the top of the program, `setUpModule = lambda: db.connect()`, once around the run, as Python's do ([ADR 239](doc/adr/0239-unittest-runs-class-and-module-fixtures.md)). `TestSuite`, `TestLoader`, `TextTestRunner`, `enterContext`, `assertWarns`, `assertLogs`, and `main`'s `argv` and other parameters are not mirrored.

A mock answers the messages of every object itself, so `m.print()` prints the mock. Give it a `spec` whose class writes its own `print`, or assign one, to have it recorded. `unittest.mock.FILTER_DIR` is not mirrored. `patch` may replace a message of a mirrored module, `Os.getcwd`, or `Sys.argv`, which a program cannot assign. It refuses a builtin such as `int`, as Python does, and a name a class computes, such as `Os.name`.

### `Cmd`

Python's `cmd` module, as a class with no instances that holds `Cmd.Cmd` ([ADR 197](doc/adr/0197-cmd-builds-a-line-oriented-shell-from-a-program-s-class.md)).

| Python | POOP | Answers |
|---|---|---|
| `cmd.Cmd(completekey="tab", stdin=None, stdout=None)` | `Cmd.Cmd(...)`, the same, or a subclass | a shell; `stdin` and `stdout` are files opened as text |
| `shell.cmdloop(intro=None)` | `shell.cmdloop(...)` | none, once a command answers a true value |
| `shell.onecmd(line)`, `parseline(line)`, `columnize(list, displaywidth=80)` | the same | what the command answered, a `(command, arg, line)` tuple, none |
| `do_*`, `help_*`, `complete_*` | the program's own methods | the rest of the line reaches `do_*` as a `str` |
| `default`, `emptyline`, `precmd`, `postcmd`, `preloop`, `postloop`, `completedefault`, `completenames`, `complete_help`, `get_names`, `print_topics`, `do_help` | overridden in the subclass; `super()` reaches Python's | |
| `prompt`, `identchars`, `ruler`, `intro`, `doc_leader`, `doc_header`, `misc_header`, `undoc_header`, `nohelp`, `use_rawinput` | class or instance attributes | |
| `lastcmd`, `cmdqueue`, `completekey`, `stdin`, `stdout` | attributes of a shell | `cmdqueue` is a `list` of lines read before the input, and may be assigned |

`cmd.PROMPT` and `cmd.IDENTCHARS`, outside `cmd.__all__`, and `complete`, which readline calls, are not mirrored. A wrong kind is refused in POOP's words: `Cmd.Cmd(stdin=1)` answers `#Cmd's stdin must be a file opened as text or none, got an int`.

### `Stringprep`

Python's `stringprep` module, as a class with no instances ([ADR 198](doc/adr/0198-stringprep-is-an-injected-class-mirroring-the-stringprep-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `stringprep.in_table_a1(c)`, `in_table_b1`, `in_table_c11`, `in_table_c12`, `in_table_c11_c12`, `in_table_c21`, `in_table_c22`, `in_table_c21_c22`, `in_table_c3` to `in_table_c9`, `in_table_d1`, `in_table_d2` | `Stringprep.in_table_a1(c)` and so on; `c` a `str` of one character | a `bool` |
| `stringprep.map_table_b2(c)`, `stringprep.map_table_b3(c)` | `Stringprep.map_table_b2(c)`, `Stringprep.map_table_b3(c)` | a `str` |

The sets the lookups read, `b1_set`, `b3_exceptions`, `c22_specials` and `c6_set` to `c9_set`, are not mirrored. A wrong kind is refused in POOP's words: `Stringprep.in_table_a1("ab")` answers `#in_table_a1 expects a str of one character, got a str of length 2`.

### `Pickletools`

Python's `pickletools` module, as a class with no instances ([ADR 199](doc/adr/0199-pickletools-is-an-injected-class-mirroring-the-pickletools-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `pickletools.dis(pickle, out=None, memo=None, indentlevel=4, annotate=0)` | `Pickletools.dis(pickle, out=None, indentlevel=4, annotate=0)`; `pickle` a `bytes`, `out` a file opened as text or none | none; prints the opcodes |
| `pickletools.genops(pickle)` | `Pickletools.genops(pickle)` | a `list` of `(name, arg, pos)` tuples |
| `pickletools.optimize(p)` | `Pickletools.optimize(p)` | a `bytes` |

A pickle is a `bytes`, never a file. `dis` has no `memo`, which only carries Python's objects from one call to the next. A pickle `pickletools` cannot read is refused as a `ValueError` in its own words: `Pickletools.dis(b"")` answers `pickle exhausted before seeing STOP`.

### `Linecache`

Python's `linecache` module, as a class with no instances ([ADR 200](doc/adr/0200-linecache-is-an-injected-class-mirroring-the-linecache-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `linecache.getline(filename, lineno, module_globals=None)` | `Linecache.getline(filename, lineno)`; `filename` a `str` or a `Path` | a `str`, empty when the line is not there |
| `linecache.checkcache(filename=None)` | `Linecache.checkcache(filename=None)` | none |
| `linecache.clearcache()` | `Linecache.clearcache()` | none |

`lazycache` and `getline`'s `module_globals` are not mirrored: both read a module's loader, and a POOP program has no modules. The disk is reached with no sandbox (ADR 111). A wrong kind is refused in POOP's words: `Linecache.getline(5, 1)` answers `#getline expects a str or a path, got an int`.

### `Fileinput`

Python's `fileinput` module, as a class with no instances ([ADR 351](doc/adr/0351-fileinput-mirrors-python-s-fileinput-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `fileinput.input(files=None, inplace=False, backup="", *, mode="r", openhook=None, encoding=None, errors=None)`, `fileinput.FileInput(…)` | the same; `files` a `str`, a path or a collection of them; `openhook` a block that answers a `File` | a `FileInput`, an iterator of its lines; `With` closes it |
| `f.readline()` | the same | a `str` or a `bytes`, empty at the end |
| `f.filename()`, `f.lineno()`, `f.filelineno()`, `f.fileno()`, `f.isfirstline()`, `f.isstdin()` | the same, and as messages of `Fileinput` for the last `Fileinput.input` | the name as it was given, or `None`; an `int`; a `bool` |
| `f.nextfile()`, `f.close()` | the same, and as messages of `Fileinput` | `None` |
| `fileinput.hook_compressed(filename, mode, *, encoding=None, errors=None)`, `fileinput.hook_encoded(encoding, errors=None)` | the same | a `File`; a block to pass as `openhook` |

With no `Fileinput.input` begun, the messages of the class raise `RuntimeError`: `no input is active — start one with Fileinput.input`. A wrong kind is refused in POOP's words: `Fileinput.input(5)` answers `#input's files must be a str, a path or a collection of them, got an int`.

### `Queue`

Python's `queue` module, as a class with no instances that holds its queues and exceptions ([ADR 201](doc/adr/0201-queue-is-an-injected-class-whose-queues-never-wait.md), [ADR 230](doc/adr/0230-a-queue-waits-as-python-s-does.md)).

| Python | POOP | Answers |
|---|---|---|
| `queue.Queue(maxsize=0)`, `queue.LifoQueue(maxsize=0)`, `queue.PriorityQueue(maxsize=0)` | `Queue.Queue(maxsize=0)` and so on | a queue |
| `queue.SimpleQueue()` | `Queue.SimpleQueue()` | a queue with no bound and no task count |
| `q.put(item, block=True, timeout=None)`, `q.put_nowait(item)` | the same | none; when full, waits for `timeout` seconds or until another thread takes, then `Queue.Full` |
| `q.get(block=True, timeout=None)`, `q.get_nowait()` | the same | the item; when empty, waits for `timeout` seconds or until another thread puts, then `Queue.Empty` |
| `q.task_done()`, `q.join()` | the same | none; `join` waits until every item put has had its `task_done` |
| `q.qsize()`, `q.empty()`, `q.full()`, `q.maxsize` | the same | an `int`, a `bool`, a `bool`, an `int` |
| `q.shutdown(immediate=False)` | the same | none; then `put` raises `Queue.ShutDown`, and so does `get` once the queue is empty |
| `queue.Empty`, `queue.Full`, `queue.ShutDown` | `Queue.Empty`, `Queue.Full`, `Queue.ShutDown` | exceptions `except_` catches |

`block` and `timeout` are checked, a `bool` and a non-negative number or none. With `block` true and no `timeout`, `get` on an empty queue waits until another thread puts, forever if none does, as in Python. `Queue.Queue().get(True, -1)` answers `#get's timeout must be non-negative, got -1`.

### `Atexit`

Python's `atexit` module, as a class with no instances ([ADR 202](doc/adr/0202-atexit-runs-a-program-s-handlers-when-the-interpreter-exits.md)).

| Python | POOP | Answers |
|---|---|---|
| `atexit.register(func, *args, **kwargs)` | `Atexit.register(block, *args, **kwargs)` | the block |
| `atexit.unregister(func)` | `Atexit.unregister(block)` | none |

The blocks run when the interpreter exits, after the report of an error that ended the program, last registered first. One that fails is reported on standard error as `Exception ignored in an Atexit handler: ValueError: boom`, and the others still run. That holds for one that calls `exit()` too: it is reported as `SystemExit: 3`, the others run, and the program's status is left as it was, as in Python ([ADR 235](doc/adr/0235-an-atexit-handler-s-exit-does-not-stop-the-others.md)). A handler that is not a block is refused: `Atexit.register(5)` answers `#register expects a block, got an int — write .register(lambda: …)`.

### `Webbrowser`

Python's `webbrowser` module, as a class with no instances ([ADR 203](doc/adr/0203-webbrowser-is-an-injected-class-mirroring-the-webbrowser-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `webbrowser.open(url, new=0, autoraise=True)`, `open_new(url)`, `open_new_tab(url)` | `Webbrowser.open(url, new=0, autoraise=True)` and so on | a `bool`: whether a browser took the URL |
| `webbrowser.get(using=None)` | `Webbrowser.get(using=None)` | a `BaseBrowser`; `Webbrowser.Error` when none is found |
| `webbrowser.register(name, klass, instance=None, *, preferred=False)` | `Webbrowser.register(name, None, browser, preferred=False)`; `browser` one `get` answered | none |
| `webbrowser.Error` | `Webbrowser.Error` | the exception `except_` catches |
| `controller.name`, `controller.open(...)`, `open_new`, `open_new_tab` | the same on a `BaseBrowser` | a `str`; a `bool` |

`register` takes no class: a program has no browser class of its own to give, so `klass` must be none. The URL goes to the browser with no sandbox, as `Subprocess` runs a program (ADR 194). A wrong kind is refused in POOP's words: `Webbrowser.open(5)` answers `#open's url must be a str, got an int`.

### `Mmap`

Python's `mmap` module, as a class with no instances that holds `Mmap.mmap` ([ADR 204](doc/adr/0204-mmap-maps-a-file-opened-as-bytes.md)).

| Python | POOP | Answers |
|---|---|---|
| `mmap.mmap(fileno, length, access=ACCESS_DEFAULT, offset=0)` | `Mmap.mmap(file, length, access=Mmap.ACCESS_DEFAULT, offset=0)`; `file` a descriptor, a file opened as bytes, or `-1` | an `mmap` |
| `mmap.ACCESS_DEFAULT`, `ACCESS_READ`, `ACCESS_WRITE`, `ACCESS_COPY`, `PAGESIZE`, `ALLOCATIONGRANULARITY` | `Mmap.ACCESS_DEFAULT` and so on | an `int` |
| `mmap.error` | `Mmap.error` | `OSError` |
| `len(m)`, `m[i]`, `m[i] = b`, `m[a:b]` | `m.len()`, `m.at(i)`, `m.at_put(i, b)`, `m.slice(a, b)` | an `int`, an `int`, the map, a `bytes` |
| `m.read(n=None)`, `m.readline()`, `m.read_byte()` | the same | a `bytes`, a `bytes`, an `int` |
| `m.write(data)`, `m.write_byte(b)` | the same | an `int`, none |
| `m.find(sub, start, end)`, `m.rfind(sub, start, end)` | the same | an `int`, `-1` when not found |
| `m.seek(pos, whence=0)`, `m.tell()`, `m.seekable()`, `m.size()` | the same | an `int`, an `int`, a `bool`, an `int` |
| `m.flush(offset=0, size=-1)`, `m.move(dest, src, count)`, `m.resize(newsize)`, `m.close()` | the same | none |
| `m.closed`, `with m:` | `m.closed`, `With(lambda: m)` | a `bool`; the map, closed after |

The Unix constructor's `flags` and `prot`, and the `MAP_*`, `PROT_*`, `MADV_*` and `MS_*` constants, `madvise` and `set_name`, are not mirrored: `access` says what a program needs, on every system. The disk is reached with no sandbox (ADR 111). `Mmap.mmap("data.bin", 4)` answers `#mmap's file must be a descriptor, a file opened as bytes, or -1 for memory no file backs, got a str`.

### `Threading`

Python's `threading` module, as a class with no instances that holds its classes, functions and constants ([ADR 227](doc/adr/0227-threading-runs-a-program-s-blocks-on-threads.md)).

| Python | POOP | Answers |
|---|---|---|
| `threading.Thread(group=None, target=None, name=None, args=(), kwargs=None, *, daemon=None, context=None)` | `Threading.Thread(target=block, …)` and so on; `context` a `Contextvars.Context` | a `Thread` |
| `t.start()`, `t.run()`, `t.join(timeout=None)`, `t.is_alive()` | the same | none, none, none, a `bool` |
| `t.name`, `t.daemon`, `t.ident`, `t.native_id` | the same; `name` and `daemon` can be assigned | a `str`, a `bool`, an `int` or none, an `int` or none |
| `class Worker(threading.Thread): def run(self): …` | the same, with `Threading.Thread` | a `Thread` that runs its own `run` |
| `threading.Timer(interval, function, args=None, kwargs=None)`, `t.cancel()` | `Threading.Timer(interval, block, …)` | a `Timer`, a `Thread`; none |
| `threading.Lock()`, `threading.RLock()` | `Threading.Lock()`, `Threading.RLock()` | a `lock`, an `RLock` |
| `l.acquire(blocking=True, timeout=-1)`, `l.release()`, `l.locked()` | the same | a `bool`, none, a `bool` |
| `with lock:` | `With(lambda: lock).do(lambda held: …)` | `held` is `True`; released after |
| `threading.Condition(lock=None)` | `Threading.Condition(lock=None)`; `lock` a `Lock` or an `RLock` | a `Condition` |
| `c.acquire()`, `c.release()`, `c.locked()` | the same, sent to its lock | a `bool`, none, a `bool` |
| `c.wait(timeout=None)`, `c.wait_for(predicate, timeout=None)`, `c.notify(n=1)`, `c.notify_all()` | the same; `predicate` a block | a `bool`, what the block last answered, none, none |
| `threading.Semaphore(value=1)`, `threading.BoundedSemaphore(value=1)` | `Threading.Semaphore(value=1)` and so on | a semaphore |
| `s.acquire(blocking=True, timeout=None)`, `s.release(n=1)` | the same | a `bool`, none |
| `threading.Event()`, `e.set()`, `e.clear()`, `e.is_set()`, `e.wait(timeout=None)` | `Threading.Event()` and the same | an `Event`, none, none, a `bool`, a `bool` |
| `threading.Barrier(parties, action=None, timeout=None)` | the same; `action` a block | a `Barrier` |
| `b.wait(timeout=None)`, `b.reset()`, `b.abort()`, `b.parties`, `b.n_waiting`, `b.broken` | the same | an `int`, none, none, an `int`, an `int`, a `bool` |
| `threading.local()` | `Threading.local()`, or a subclass of it | an object each thread sees its own attributes of |
| `threading.current_thread()`, `main_thread()`, `enumerate()`, `active_count()` | `Threading.current_thread()` and so on | a `Thread`, a `Thread`, a `list`, an `int` |
| `threading.get_ident()`, `get_native_id()`, `stack_size(size=0)` | the same | an `int` |
| `threading.excepthook = hook`, `threading.ExceptHookArgs` | `Threading.excepthook = lambda args: …`, `Threading.ExceptHookArgs` | `args.exc_type`, `args.exc_value`, `args.exc_traceback`, `args.thread` |
| `threading.serialize_iterator(it)`, `synchronized_iterator(func)`, `concurrent_tee(it, n=2)` | the same; `func` a block | an iterator, a block, a `tuple` of iterators |
| `threading.TIMEOUT_MAX`, `ThreadError`, `BrokenBarrierError` | `Threading.TIMEOUT_MAX` and so on | a `float`; `RuntimeError`; the exception `except_` catches |

A `timeout`, here and wherever Python takes one, is an `int`, a `float`, a `Fraction`, a `Decimal` or an object with a `__float__` or an `__index__` ([ADR 340](doc/adr/0340-an-argument-takes-every-kind-python-takes.md)).

`settrace`, `setprofile`, `gettrace`, `getprofile`, `settrace_all_threads` and `setprofile_all_threads` are not mirrored: they hand a program the interpreter's frames. A thread's error is printed on standard error as `Exception in thread <name>:` and the uncaught report's traceback, unless the program assigned its own hook; `Threading.excepthook = None` puts the default back. A program ends when its last thread that is not a daemon ends, even when the main thread failed or called `exit()`, as in Python; the main thread's error is reported once they end. Python's refusals are raised as their mirrors: `Threading.Lock().release()` answers `RuntimeError: release unlocked lock`, and `Threading.Lock().acquire("yes")` answers `#acquire's blocking must be a bool, got a str`.

### `Concurrent`

Python's `concurrent` package, as a class with no instances holding `futures`, itself a class with no instances ([ADR 257](doc/adr/0257-concurrent-futures-runs-blocks-on-threads-and-forked-children.md)).

| Python | POOP | Answers |
|---|---|---|
| `ThreadPoolExecutor(max_workers=None, thread_name_prefix="", initializer=None, initargs=())` | `Concurrent.futures.ThreadPoolExecutor(4)`, and so on; `initializer` a block | an executor; `With` shuts it down |
| `p.terminate_workers()`, `p.kill_workers()`, on a `ProcessPoolExecutor` | the same | none; a call that was running fails with `BrokenProcessPool` |
| `ProcessPoolExecutor(max_workers=None, mp_context=None, initializer=None, initargs=(), *, max_tasks_per_child=None)` | the same; each call runs in a child forked for it, so `mp_context` is `Multiprocessing.get_context("fork")` or none | an executor |
| `executor.submit(fn, *args, **kwargs)`, `map(fn, *iterables, timeout=None, chunksize=1)`, `shutdown(wait=True, *, cancel_futures=False)` | the same; `fn` a block | a `Future`; an iterator of the answers, in order; `None` |
| `class E(Executor): def submit(self, fn, *args, **kwargs): ...` | `class E(Concurrent.futures.Executor)` | an executor whose `map` and `With` send its `submit` |
| `future.result(timeout=None)`, `exception(timeout=None)`, `done()`, `running()`, `cancelled()`, `cancel()`, `add_done_callback(fn)` | the same; `fn` a block, sent the future | the answer, raising the block's error again; the error; a `bool` |
| `Future()`, `set_result`, `set_exception`, `set_running_or_notify_cancel` | `Concurrent.futures.Future()`, and so on | `None`; a `bool` |
| `wait(fs, timeout=None, return_when=ALL_COMPLETED)`, `as_completed(fs, timeout=None)` | the same; `FIRST_COMPLETED`, `FIRST_EXCEPTION` and `ALL_COMPLETED` are `Concurrent.futures`'s | a `(done, not_done)` tuple of `set`s; an iterator of the futures as they finish |
| `CancelledError`, `TimeoutError`, `InvalidStateError`, `BrokenExecutor` | `Concurrent.futures.CancelledError`, and so on; `TimeoutError` is the builtin | exception classes; a child that dies raises `BrokenProcessPool`, a `BrokenExecutor` |

`InterpreterPoolExecutor` stays out: it runs code in another interpreter, which a block cannot reach. `Concurrent()` and `Concurrent.futures()` are refused.

### `Weakref`

Python's `weakref` module, as a class with no instances ([ADR 258](doc/adr/0258-weakref-mirrors-python-s-weakref-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `weakref.ref(obj, callback=None)`, `ReferenceType` | `Weakref.ref(obj, lambda r: …)`; called, `r()` | a reference; the object, or `None` once it is gone. The block is sent the reference |
| `weakref.proxy(obj, callback=None)`, `ProxyType`, `CallableProxyType`, `ProxyTypes` | the same | Python's proxy: every message goes to the object, and `ReferenceError` once it is gone |
| `WeakKeyDictionary(dict=None)`, `keyrefs()` | `Weakref.WeakKeyDictionary()`; `d.at_put(obj, value)`, `d.at(obj)`, and every read message a `dict` answers | a mapping whose entry goes with its key; a `list` of references |
| `WeakValueDictionary(dict=None)`, `valuerefs()` | the same, the entry going with its value | a mapping; a `list` of references |
| `WeakSet(data=None)` | `Weakref.WeakSet([a, b])`; `add`, `discard`, `remove`, `pop`, `union`, `issubset`, `\|`, `&`, `-`, `^`, `<=` and the rest | a set whose element goes with it |
| `WeakMethod(obj.method)` | `Weakref.WeakMethod(obj.message)` | a reference to the bound message, alive while its receiver is |
| `finalize(obj, func, *args, **kwargs)`, `detach()`, `peek()`, `alive`, `atexit` | the same; `func` a block | a finalizer, sent once when the object goes, when called, or at exit |
| `getweakrefcount(obj)`, `getweakrefs(obj)` | the same | an `int`; a `list` of the references and proxies |

A reference's `__callback__` is a dunder attribute, which a program does not read: it keeps the block it handed. `Weakref()` is refused.

### `Abc`

Python's `abc` module, as a class with no instances ([ADR 269](doc/adr/0269-abc-mirrors-python-s-abc-module.md)).

| Python | POOP | Answers |
|---|---|---|
| `class Shape(ABC):` | `class Shape(Abc.ABC):` | a class that cannot be created while a method marked abstract has no implementation |
| `@abstractmethod`, also under `@classmethod` or `@property` | `@Abc.abstractmethod` | the method, marked |
| `update_abstractmethods(cls)` | `Abc.update_abstractmethods(cls)`, after a method is added to `cls` | `cls` |

`Shape()` is refused with `Shape is abstract and cannot be created — it has no implementation for #area`. `ABCMeta`, `register` and `get_cache_token` are left out, since every POOP class has the one metaclass, and so are the deprecated `abstractclassmethod`, `abstractstaticmethod` and `abstractproperty`. `Abc()` is refused.

### `Typing`

Python's `typing` module, as a class with no instances ([ADR 274](doc/adr/0274-typing-mirrors-python-s-typing-module.md)). An annotation is written as in Python ([ADR 273](doc/adr/0273-an-annotation-takes-python-s-own-notation.md)), with `Typing.` before each of `typing`'s names.

| Python | POOP | Answers |
|---|---|---|
| `tag: Optional[str] = None` | `tag: Typing.Optional[str] = None` | `typing`'s own form, read by `dataclass` |
| `count: ClassVar[int] = 0` in a dataclass | `count: Typing.ClassVar[int] = 0` | a class variable, not a field |
| `cast(int, value)`, `assert_type(value, int)` | `Typing.cast(int, value)`, `Typing.assert_type(value, int)` | `value` |
| `assert_never(arg)` | `Typing.assert_never(arg)` | raises `AssertionError: Expected code to be unreachable, but got: 3` |
| `reveal_type(obj)` | `Typing.reveal_type(obj)` | `obj`, after writing `Runtime type is 'int'` to standard error |
| `T = TypeVar("T", bound=Shape)` | `T = Typing.TypeVar("T", bound=Shape)` | `typing`'s own `TypeVar`, also `ParamSpec`, `TypeVarTuple` and `NewType` |
| `@overload`, `@final`, `@override` | `@Typing.overload`, `@Typing.final`, `@Typing.override` | what they mark |
| `if TYPE_CHECKING:` | `Typing.TYPE_CHECKING.if_true(block)` | never runs: `TYPE_CHECKING` is false |
| `class Stack(Generic[T])`, `class IntStack(Stack[int])` | `class Stack(Typing.Generic[T])`, `class IntStack(Stack[int])` | a POOP class |
| `Box[int](3)` | the same | a `Box`, as Python's explicit type arguments make one; a value read this way, `xs[0]()`, is refused when it runs ([ADR 283](doc/adr/0283-a-generic-class-is-called-with-its-type-arguments.md)) |
| `class Box[T]:`, `def first[T](self, xs: list[T]) -> T`, `type Pairs = list[tuple[int, int]]` | as written | a POOP class, a method, `typing`'s `TypeAliasType` |
| `@runtime_checkable class Shape(Protocol)` | `@Typing.runtime_checkable` over `class Shape(Typing.Protocol)` | a POOP class; `isinstance(x, Shape)` answers as Python's |
| `class Point(NamedTuple)` | `class Point(Typing.NamedTuple)`, or `Typing.NamedTuple("Point", [("x", int)])` | a POOP `namedtuple` |
| `class Movie(TypedDict)` | `class Movie(Typing.TypedDict)`, or `Typing.TypedDict("Movie", {"title": str})` | a class whose call answers a POOP `dict` |

What `TypeVar` answers, and every annotation name, is `typing`'s own object: `str(T)` reads `~T`, and it does not answer POOP's messages: `T.print()` is refused with `typing.TypeVar does not understand #print — it is typing's own object and answers no POOP message` ([ADR 284](doc/adr/0284-a-python-object-refuses-a-message-in-poop-s-words.md)). `get_type_hints`, `get_origin`, `get_args` and the other readers of annotations are left out. A `TypedDict` class takes no `total=`, since a class statement takes no keyword: mark a key `Typing.NotRequired` instead. A subscript outside an annotation, a base list, a type alias or a called class stays refused ([ADR 275](doc/adr/0275-generic-classes-and-type-aliases-are-written-as-in-python.md)), so `Typing.cast(list[int], value)` has no POOP form. `Typing()` is refused.

### `Signal`

Python's `signal` module, as a class with no instances that holds its functions, enums and constants ([ADR 228](doc/adr/0228-signal-runs-a-block-when-a-signal-arrives.md)).

| Python | POOP | Answers |
|---|---|---|
| `signal.signal(signalnum, handler)` | `Signal.signal(signalnum, block)`; `block` takes `signum` and `frame`, and `frame` is `None` | the handler it replaced |
| `signal.getsignal(signalnum)` | the same | the block, `SIG_DFL`, `SIG_IGN`, `default_int_handler` or `None` |
| `signal.SIG_DFL`, `SIG_IGN`, `default_int_handler` | `Signal.SIG_DFL` and so on | a `Handlers` member, a `Handlers` member, a block raising `KeyboardInterrupt` |
| `signal.SIGINT`, `signal.Signals`, `Handlers`, `Sigmasks` | `Signal.SIGINT`, `Signal.Signals` and so on | a `Signals` member, an `int`; the three `IntEnum`s |
| `signal.raise_signal(n)`, `pause()`, `alarm(seconds)` | the same | none, none, an `int` |
| `signal.setitimer(which, seconds, interval=0.0)`, `getitimer(which)` | the same | a `tuple` of two `float`s |
| `signal.strsignal(n)`, `valid_signals()`, `siginterrupt(n, flag)` | the same | a `str` or none, a `set`, none |
| `signal.pthread_kill(thread_id, n)`, `pthread_sigmask(how, mask)`, `sigpending()` | the same; `thread_id` from `Threading.get_ident()` | none, a `set`, a `set` |
| `signal.sigwait(sigset)`, `sigwaitinfo(sigset)`, `sigtimedwait(sigset, timeout)` | the same | a `Signals` member, a `struct_siginfo`, a `struct_siginfo` or none |
| `signal.set_wakeup_fd(fd, *, warn_on_full_buffer=True)`, `pidfd_send_signal(pidfd, n, siginfo=None, flags=0)` | the same; the descriptors from `Os.pipe()` and `Os.pidfd_open(pid)` ([ADR 355](doc/adr/0355-a-descriptor-goes-where-python-takes-one.md)) | the `int` it replaced, none |
| `signal.struct_siginfo`, `ItimerError`, `NSIG`, `ITIMER_REAL` | `Signal.struct_siginfo` and so on | a `tuple` with named fields, the exception `except_` catches, `int`s |

A handler runs on the main thread, and an error it raises surfaces where the signal arrived. Python's refusals are raised as their mirrors: `Signal.signal(Signal.SIGKILL, Signal.SIG_IGN)` answers `OSError: Invalid argument`, and `Signal.signal(Signal.SIGUSR1, 5)` answers `#signal's handler must be Signal.SIG_IGN, Signal.SIG_DFL or a block taking the signal number and the frame, got an int`.

### `Multiprocessing`

Python's `multiprocessing` module, as a class with no instances that holds its processes, pools, managers, shared values, queues, pipes, locks, contexts and exceptions ([ADR 229](doc/adr/0229-multiprocessing-runs-a-block-in-a-forked-process.md), [ADR 249](doc/adr/0249-a-pool-forks-its-workers-for-each-call.md), [ADR 250](doc/adr/0250-a-manager-holds-poop-values-in-a-forked-server.md), [ADR 251](doc/adr/0251-shared-ctypes-hold-c-values-the-processes-share.md)).

| Python | POOP | Answers |
|---|---|---|
| `multiprocessing.get_context(method=None)` | `Multiprocessing.get_context("fork")` | a `ForkContext`, `SpawnContext` or `ForkServerContext`, holding the functions below |
| `multiprocessing.set_start_method(method, force=False)`, `get_start_method(allow_none=False)`, `get_all_start_methods()` | the same | none, a `str` or none, a `list` of `str`s; `get_start_method()` answers `fork` where the program chose none |
| `ctx.Process(group=None, target=None, name=None, args=(), kwargs=None, *, daemon=None)` | the same; `target` a block | a `ForkProcess`; `Multiprocessing.Process` reads the start method when it starts, "fork" if the program chose none |
| `p.start()`, `p.run()`, `p.join(timeout=None)`, `p.is_alive()`, `p.interrupt()`, `p.terminate()`, `p.kill()`, `p.close()` | the same | none, but a `bool` for `is_alive` |
| `p.name`, `p.daemon`, `p.pid`, `p.ident`, `p.exitcode`, `p.authkey`, `p.sentinel` | the same; `name`, `daemon` and `authkey` can be assigned | a `str`, a `bool`, an `int` or none, the same, the same, a `bytes`, a descriptor that is ready once the process ends ([ADR 355](doc/adr/0355-a-descriptor-goes-where-python-takes-one.md)) |
| `class Worker(multiprocessing.Process): def run(self): …` | the same, with `Multiprocessing.Process` | a process that runs its own `run` |
| `ctx.Queue(maxsize=0)`, `JoinableQueue(maxsize=0)`, `SimpleQueue()` | the same | a queue whose `put` and `get` carry POOP values |
| `q.put(obj, block=True, timeout=None)`, `q.get(block=True, timeout=None)`, `put_nowait`, `get_nowait`, `qsize`, `empty`, `full`, `close`, `join_thread`, `cancel_join_thread`, `task_done`, `join` | the same | none, the value; `Queue.Empty` and `Queue.Full` as in Python |
| `ctx.Pipe(duplex=True)` | the same | a `tuple` of two `Connection`s |
| `c.send(obj)`, `c.recv()`, `c.send_bytes(buf, offset=0, size=None)`, `c.recv_bytes(maxlength=None)`, `c.recv_bytes_into(buf, offset=0)`, `c.fileno()`, `c.poll(timeout=0.0)`, `c.close()`, `with c:` | the same; `buf` a `bytearray`; `With(lambda: c)` | none, the value, none, a `bytes`, an `int`, an `int`, a `bool`, none |
| `ctx.Lock()`, `RLock()`, `Semaphore(value=1)`, `BoundedSemaphore(value=1)`, `Condition(lock=None)`, `Event()`, `Barrier(parties, action=None, timeout=None)` | the same; `action` a block | Python's own, shared by the processes; the locks entered with `With` |
| `multiprocessing.current_process()`, `parent_process()`, `active_children()`, `cpu_count()`, `freeze_support()` | the same | a `Process`, a `Process` or none, a `list`, an `int`, none |
| `multiprocessing.Pool(processes=None, initializer=None, initargs=(), maxtasksperchild=None, context=None)`, `ctx.Pool(...)` | the same; `initializer` a block | a `Pool`, whose workers are forked for each call; `With` terminates it |
| `multiprocessing.Value(typecode, *args, lock=True)`, `Array(typecode, size_or_initializer, lock=True)`, `RawValue(...)`, `RawArray(...)`, `ctx.Value(...)` and so on | the same; `typecode` a `str`, `a[i]` is `a.at(i)`, and `a[1:3]` is `a.slice(1, 3)` | a `Synchronized`, `SynchronizedArray` or `SynchronizedString` with `value` or `at`, `at_put` and `len`, `get_lock` and `get_obj`; or the raw `c_int`, `c_double_Array_4` and so on |
| `multiprocessing.Manager()`, `ctx.Manager()` | the same | a started `SyncManager`, whose `list`, `dict`, `set`, `Namespace`, `Value`, `Array`, `Lock`, `RLock`, `Semaphore`, `BoundedSemaphore`, `Condition`, `Event`, `Barrier`, `Queue` and `JoinableQueue` answer proxies; `With` shuts it down |
| `pool.map(func, iterable, chunksize=None)`, `starmap`, `apply(func, args=(), kwds={})`, `imap(func, iterable, chunksize=1)`, `imap_unordered` | the same; `func` a block | a `list`, a `list`, the answer, an iterator in order, an iterator as the answers come |
| `pool.map_async(func, iterable, chunksize=None, callback=None, error_callback=None)`, `starmap_async`, `apply_async` | the same | a `MapResult` or `ApplyResult`, whose `get(timeout=None)`, `wait`, `ready` and `successful` answer as Python's |
| `pool.close()`, `pool.terminate()`, `pool.join()` | the same | none |
| `multiprocessing.ProcessError`, `BufferTooShort`, `TimeoutError`, `AuthenticationError` | `Multiprocessing.ProcessError` and so on | the exception `except_` catches |

A pool forks its workers for each call, so a block made after the pool was built runs in them, and a worker's error is raised again in the program with its class: `Multiprocessing.Pool(2).map(lambda n: 1 // n, [0])` raises `ZeroDivisionError`. A manager's server holds POOP values, and a proxy sends it each message with its arguments written by `Pickle`; a message that takes a block runs on a copy, and one that would change the value that way raises `Pickle.PicklingError`, unless the block or the class is one of POOP's, as in `shared.sort(key=str)`, which the server has too ([ADR 250](doc/adr/0250-a-manager-holds-poop-values-in-a-forked-server.md)). A proxy stored inside a managed value, `BaseManager`, `register` and the manager's `Pool` are not mirrored. `Value`, `Array`, `RawValue` and `RawArray` take a typecode, since POOP has no `ctypes` types ([ADR 251](doc/adr/0251-shared-ctypes-hold-c-values-the-processes-share.md)). The logger functions and the pickling and interpreter settings are not mirrored. A child's error is printed on its standard error as `Process <name>:` and the uncaught report's traceback, and the child ends with status 1. `Multiprocessing.get_context("spawn").Process(target=lambda: 1).start()` answers `PicklingError: a 'spawn' process is sent its target pickled, and a block does not pickle — a block runs in a 'fork' process, from Multiprocessing.get_context('fork')`.

### `Sys`

Python's `sys` module, as a class with no instances ([ADR 254](doc/adr/0254-sys-mirrors-what-a-program-reads-of-its-run.md)).

| Python | POOP | Answers |
|---|---|---|
| `sys.argv`, `sys.orig_argv` | `Sys.argv`, `Sys.orig_argv` | a `list` of `str`s, read when sent |
| `sys.stdin`, `sys.stdout`, `sys.stderr` | the same | a `File` opened as text, the stream in place when sent |
| `sys.stdout = f` | `Sys.stdout = f`; `f` a `File` opened as text, or `None` | puts the stream in place; `None`, which is also what a closed stream answers, drops what is written; another kind is refused |
| `print(x, file=f)` | `x.print(file=f)` | none, after writing to `f` |
| `sys.exit(status=None)` | `Sys.exit(status)` | raises `SystemExit`, which `except_(SystemExit, …)` catches |
| `sys.exception()` | `Sys.exception()` | the exception a handler holds, or none |
| `sys.platform`, `version`, `hexversion`, `api_version`, `abiflags`, `byteorder`, `maxsize`, `maxunicode`, `float_repr_style`, `copyright`, `executable`, `prefix`, `base_prefix`, `exec_prefix`, `base_exec_prefix`, `platlibdir`, `builtin_module_names`, `stdlib_module_names`, `warnoptions` | `Sys.platform` and so on | the value Python's holds |
| `sys.version_info`, `float_info`, `int_info`, `hash_info`, `thread_info`, `flags` | `Sys.version_info` and so on | a tuple whose fields read by name, as `Sys.version_info.major` |
| `sys.getdefaultencoding()`, `getfilesystemencoding()`, `getfilesystemencodeerrors()`, `get_int_max_str_digits()`, `set_int_max_str_digits(n)`, `is_finalizing()` | the same | a `str`, an `int`, none or a `bool` |

The names that hand a program the interpreter's own machinery are left out: `modules`, `path`, `meta_path`, `path_hooks`, `path_importer_cache`, `exc_info`, which answers a traceback's frames, `getrefcount`, `getsizeof`, `getallocatedblocks`, `getunicodeinternedsize`, `intern`, `getrecursionlimit` and `setrecursionlimit`, which POOP's own recursion budget answers for, `getswitchinterval` and `setswitchinterval`, `settrace`, `gettrace`, `setprofile`, `getprofile`, `call_tracing`, `monitoring`, `audit` and `addaudithook`, the hooks (`displayhook`, `excepthook`, `breakpointhook`, `unraisablehook`, `get_asyncgen_hooks`, `set_asyncgen_hooks`), the lazy-import and stack-trampoline controls, `remote_exec`, `is_remote_debug_enabled`, `getdlopenflags`, `setdlopenflags`, `pycache_prefix`, `dont_write_bytecode`, `implementation`, `abi_info` and the coroutine origin tracking. `Sys.stdout = 3` answers `Sys.stdout must be a file opened as text, got an int`, and `"x".print(file=3)` answers `#print's file must be a file opened as text, got an int`.

### Builtins a program may call

| Allowed | Why |
|---|---|
| `__build_class__` | what the `class` statement itself calls |
| `__name__` | read while creating a class |
| `super` | already the documented allowance — without it inheritance breaks entirely |
| `classmethod` / `staticmethod` / `property` | class-definition machinery with no message-passing substitute, by the same argument as `super`; `examples/patterns/` uses the first two |

## Rewrites

The transformers rewrite the source before it runs, so that no bare Python value reaches the program.

| Python | AST node | Replacement |
|---|---|---|
| `int` | `ast.Constant(value=int)` (except `bool`) | `_poop_int(n)` |
| `int` | `ast.UnaryOp(USub, Constant(int))` | `_poop_int(-n)` — collapsed negative literal |
| `int` | `ast.Call` with `int(x)` or `int(s, base)` | `_poop_int_from(x)` / `_poop_int_from(s, base)` |
| `float` | `ast.Constant(value=float)` | `_poop_float(n)` |
| `float` | `ast.UnaryOp(USub, Constant(float))` | `_poop_float(-n)` — collapsed negative literal |
| `float` | `ast.Call` with `float(x)` | `_poop_float_from(x)` |
| `Ellipsis` | `ast.Constant(value=Ellipsis)` | `_poop_ellipsis` |
| `Ellipsis` | `ast.Name(id="Ellipsis")` | `_poop_ellipsis` |
| `bool` | `ast.Constant(value=True)` | `_poop_true` |
| `bool` | `ast.Constant(value=False)` | `_poop_false` |
| `bool` | `ast.Call` with `bool(x)` | `_poop_bool_from(x)` |
| `None` | `ast.Constant(value=None)` | `_poop_none` |
| `str` | `ast.Constant(value=str)` | `_poop_str(s)` |
| `str` | the docstring of a class or function | left as it is — CPython stores it as `__doc__`; wrapped, it was an expression statement built on every call |
| `str` | `ast.Call` with `str(...)` | `_poop_str_from(...)`, whatever the arity |
| `bytes` | `ast.Constant(value=bytes)` | `_poop_bytes(b)` |
| `bytes` | `ast.Call` with `bytes(x)` or `bytes(s, enc)` | `_poop_bytes_from(x)` / `_poop_bytes_from(s, enc)` |
| `list` | `ast.List` (Load context) | `_poop_list(*elts)` |
| `list` | `ast.Call` with `list(...)` | `_poop_list_from(x)` |
| `tuple` | `ast.Tuple` (Load context) | `_poop_tuple(*elts)` |
| `tuple` | `ast.Call` with `tuple(...)` | `_poop_tuple_from(x)` |
| `set` | `ast.Set` | `_poop_set(*elts)` |
| `set` | `ast.Call` with `set(...)` | `_poop_set_from(x)` |
| `dict` | `ast.Dict` (no unpacking) | `_poop_dict_from_pairs(k1, v1, k2, v2, …)` |
| `dict` | `ast.Call` with `dict(...)` | `_poop_dict_from(x)` — `x` must be `Dict` or iterable of 2-element `Tuple`/`List` pairs |
| `dict` | `ast.Dict` with `**x` | `_poop_dict_merge(…)` — each run of pairs a `_poop_dict_from_pairs`, each `**x` itself |
| `complex` | `ast.Constant(value=complex)` | `_poop_complex(v)` |
| `complex` | `ast.BinOp` combining real + imaginary literal | collapsed into `_poop_complex(r+ij)` |
| `complex` | `ast.Call` with `complex(r, i)` | `_poop_complex_from(r, i)` |
| `bytearray` | `ast.Call` with `bytearray(...)` | `_poop_bytearray_from(x)` |
| `memoryview` | `ast.Call` with `memoryview(...)` | `_poop_memoryview_from(x)` |
| `frozenset` | `ast.Call` with `frozenset(...)` | `_poop_frozenset_from(x)` |
| `frozendict` | `ast.Call` with `frozendict(...)` | `_poop_frozendict_from(x)` |
| `frozendict` | `ast.Call` with `frozendict(a, **b)` | `_poop_frozendict_from(_poop_dict_merge(...))` — the dict's fold, frozen |
| `sentinel` | `ast.Call` with `sentinel(name, repr=...)` | `_poop_sentinel_from(name, repr=...)` |
| `sentinel` | `ast.Name` `sentinel` | `_poop_sentinel_cls` — the alias, for `x.is_instance(sentinel)` and `class Marker(sentinel)` |
| `range` | `ast.Call` with `range(stop)` / `range(start, stop)` / `range(start, stop, step)` | `_poop_range(...)` → `Range` |
| `zip` | `ast.Call` with `zip(a, b, ...)` | `_poop_zip(...)`, a lazy `Zip` |
| `enumerate` | `ast.Call` with `enumerate(col)` / `enumerate(col, start)` | `_poop_enumerate(...)`, a lazy `Enumerate` |

### Classes

| Pattern | Replacement |
|---|---|
| `class Foo:` | `class Foo(_poop_object):` |
| `class Foo(object):` | `class Foo(_poop_object):` |
| `class Foo(Object):` | `class Foo(_poop_object):` — backwards-compat for explicit Smalltalk-style declarations |
| `class Foo(Bar):` | unchanged — already has a base |
