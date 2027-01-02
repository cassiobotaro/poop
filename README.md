<p align="center">
  <img src="poop.png" alt="POOP logo" width="600">
</p>

# POOP 💩

**P**ython **O**bject **O**riented **P**rogramming: Python 3.15, infected by Smalltalk.

In POOP there is no `if`, no `for`, no `print()`. Every literal is an object, and every operation is a message sent to one. `True` decides for itself, a list walks itself, a string prints itself.

```python
"Hello, World!".print()
```

POOP runs 67 validators on every program, and each one that refuses tells you what to write instead:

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

An awaited `Try`, deadlines with `AsyncWith`, tasks, locks and queues are in [the standard library guide](doc/stdlib.md#async).

## Batteries included

Most of Python's standard library is already in scope, with no import: a module under its name in PascalCase, or as the names a program would import from it (`Counter`, `dataclass`, `DateTime`). Constants are attributes and functions are messages:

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

An `import` is refused, and the refusal names the class to use instead:

```console
$ poop m.py
poop: import is forbidden — math is already in scope as Math, as in Math.sqrt(2)
  1 | import math
    | ^
```

[`doc/stdlib.md`](doc/stdlib.md) shows every one of them with a program and its output:

| Area | In scope |
|---|---|
| Numbers | [`Math`](doc/stdlib.md#math), [`Cmath`](doc/stdlib.md#cmath), [`Random`](doc/stdlib.md#random), [`Statistics`](doc/stdlib.md#statistics), [`Decimal`](doc/stdlib.md#decimal), [`Fraction`](doc/stdlib.md#fraction) |
| Text | [`String`](doc/stdlib.md#string), [`Re`](doc/stdlib.md#re), [`Textwrap`](doc/stdlib.md#textwrap), [`Unicodedata`](doc/stdlib.md#unicodedata), [`Difflib`](doc/stdlib.md#difflib), [`Shlex`](doc/stdlib.md#shlex), [`Html`](doc/stdlib.md#html), [`Pprint`](doc/stdlib.md#pprint), [`Reprlib`](doc/stdlib.md#reprlib), [`Keyword`](doc/stdlib.md#keyword), [`Stringprep`](doc/stdlib.md#stringprep), [`Codecs`](doc/stdlib.md#codecs), [`Locale`](doc/stdlib.md#locale), [`Gettext`](doc/stdlib.md#gettext) |
| Collections and functions | [`Counter`, `deque`, `defaultdict`, `OrderedDict`, `namedtuple`, `ChainMap`](doc/stdlib.md#collections), [dataclasses](doc/stdlib.md#dataclasses), [`SimpleNamespace`](doc/stdlib.md#simplenamespace), [enums](doc/stdlib.md#enum), [`Heapq`](doc/stdlib.md#heapq), [`Bisect`](doc/stdlib.md#bisect), [`Itertools`](doc/stdlib.md#itertools), [`Functools`](doc/stdlib.md#functools), [`Operator`](doc/stdlib.md#operator), [`Graphlib`](doc/stdlib.md#graphlib), [`Copy`](doc/stdlib.md#copy), [`Array`](doc/stdlib.md#array), [`Queue`](doc/stdlib.md#queue), [`Contextlib`](doc/stdlib.md#contextlib), [`Contextvars`](doc/stdlib.md#contextvars), [`Abc`](doc/stdlib.md#abc), [`Typing`](doc/stdlib.md#typing) |
| Dates and times | [`Date`, `Time`, `DateTime`, `TimeDelta`, `TimeZone`, `ZoneInfo`](doc/stdlib.md#dates-and-times), [`Calendar`](doc/stdlib.md#calendar), [`Sched`](doc/stdlib.md#sched), [`Timeit`](doc/stdlib.md#timeit) |
| Data formats | [`Json`](doc/stdlib.md#json), [`Csv`](doc/stdlib.md#csv), [`Tomllib`](doc/stdlib.md#tomllib), [`Configparser`](doc/stdlib.md#configparser), [`ElementTree`](doc/stdlib.md#elementtree), [`Plistlib`](doc/stdlib.md#plistlib), [`Email`](doc/stdlib.md#email), [`Mimetypes`](doc/stdlib.md#mimetypes), [`Struct`](doc/stdlib.md#struct), [`Pickle`](doc/stdlib.md#pickle), [`Pickletools`](doc/stdlib.md#pickletools), [`Sqlite3`](doc/stdlib.md#sqlite3), [`Colorsys`](doc/stdlib.md#colorsys), [`Wave`](doc/stdlib.md#wave) |
| Encoding and hashing | [`Base64`](doc/stdlib.md#base64), [`Binascii`](doc/stdlib.md#binascii), [`Quopri`](doc/stdlib.md#quopri), [`Hashlib`](doc/stdlib.md#hashlib), [`Hmac`](doc/stdlib.md#hmac), [`Secrets`](doc/stdlib.md#secrets), [`Uuid`](doc/stdlib.md#uuid) |
| Compression and archives | [`Zlib`](doc/stdlib.md#zlib), [`Gzip`](doc/stdlib.md#gzip), [`Bz2`](doc/stdlib.md#bz2), [`Lzma`](doc/stdlib.md#lzma), [`Zstd`](doc/stdlib.md#zstd), [`Zipfile`](doc/stdlib.md#zipfile), [`Tarfile`](doc/stdlib.md#tarfile) |
| Files and storage | [`Path`](doc/stdlib.md#path), [`Glob`](doc/stdlib.md#glob), [`Fnmatch`](doc/stdlib.md#fnmatch), [`Tempfile`](doc/stdlib.md#tempfile), [`Shutil`](doc/stdlib.md#shutil), [`Filecmp`](doc/stdlib.md#filecmp), [`Stat`](doc/stdlib.md#stat), [`Io`](doc/stdlib.md#io), [`Linecache`](doc/stdlib.md#linecache), [`Fileinput`](doc/stdlib.md#fileinput), [`Mmap`](doc/stdlib.md#mmap), [`Dbm`](doc/stdlib.md#dbm), [`Shelve`](doc/stdlib.md#shelve), [`Mailbox`](doc/stdlib.md#mailbox), [`Netrc`](doc/stdlib.md#netrc) |
| Network | [`Urllib`](doc/stdlib.md#urllib), [`Http`](doc/stdlib.md#http), [`HTTPStatus`, `HTTPMethod`](doc/stdlib.md#httpstatus-and-httpmethod), [`Ssl`](doc/stdlib.md#ssl), [`Ipaddress`](doc/stdlib.md#ipaddress), [`Smtplib`](doc/stdlib.md#smtplib), [`Poplib`](doc/stdlib.md#poplib), [`Imaplib`](doc/stdlib.md#imaplib), [`Ftplib`](doc/stdlib.md#ftplib), [`Socketserver`](doc/stdlib.md#socketserver), [`Xmlrpc`](doc/stdlib.md#xmlrpc), [`Socket`](doc/stdlib.md#socket), [`Select`](doc/stdlib.md#select), [`Selectors`](doc/stdlib.md#selectors) |
| The program and its machine | [`Argparse`](doc/stdlib.md#argparse), [`Logging`](doc/stdlib.md#logging), [`Warnings`](doc/stdlib.md#warnings), [`Traceback`](doc/stdlib.md#traceback), [`Unittest`](doc/stdlib.md#unittest), [`Cmd`](doc/stdlib.md#cmd), [`Atexit`](doc/stdlib.md#atexit), [`Os`](doc/stdlib.md#os), [`Subprocess`](doc/stdlib.md#subprocess), [`Platform`](doc/stdlib.md#platform), [`Errno`](doc/stdlib.md#errno), [`Getpass`](doc/stdlib.md#getpass), [`Pwd`](doc/stdlib.md#pwd), [`Grp`](doc/stdlib.md#grp), [`Termios`](doc/stdlib.md#termios), [`Tty`](doc/stdlib.md#tty), [`Webbrowser`](doc/stdlib.md#webbrowser), [`Threading`](doc/stdlib.md#threading), [`Signal`](doc/stdlib.md#signal), [`Multiprocessing`](doc/stdlib.md#multiprocessing), [`Sys`](doc/stdlib.md#sys), [`Async`](doc/stdlib.md#async), [`Concurrent`](doc/stdlib.md#concurrent), [`Weakref`](doc/stdlib.md#weakref) |

`open` stays banned: the disk is reached through `Path` and the classes above, and the network through the clients and servers of the Network row, with no sandbox. The list is closed, and each module in it behaves as Python's does ([ADR 286](doc/adr/0286-the-mirrored-standard-library-is-closed-and-behaves-as-python-s.md)). [`MIGRATION.md`](MIGRATION.md) lists every ban and the ADR behind it.

## Learn by example

[`examples/`](examples/) goes from hello world to the whole Gang of Four catalogue: Composite in place of `isinstance`, State in place of `if`, Null Object in place of `None` checks.

## Where to next

- [`examples/`](examples/): every example program, grouped by what it teaches
- [`MIGRATION.md`](MIGRATION.md): the Python → POOP recipe book, with every ban, rewrite and type
- [`doc/adr/`](doc/adr/): the decision log, why each of them exists
- [`CONTRIBUTING.md`](CONTRIBUTING.md): dev setup and conventions
- [Issues](https://github.com/cassiobotaro/poop/issues): bugs and ideas
