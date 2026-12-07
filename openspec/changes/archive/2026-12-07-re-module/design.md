# Design

The decision, its alternatives and its consequences are ADR 99
(`doc/adr/0099-re-is-an-injected-class-mirroring-the-re-module.md`). This file
keeps what is specific to the change.

## 1. `Re` is built like `Math` and `Random`

`poop/types/re_.py` holds a `@final` class `Re(Object, name="Re")` with
`__slots__ = ()`, a `__new__` that refuses, its functions as
`@staticmethod`s and its constants as class attributes.
`poop/transformers/re_.py` holds `NAMESPACE = {"Re": Re}`, added to
`_BINDING_SOURCES` after `_RANDOM_NAMESPACE`, which also reserves the name.

## 2. Flags are `int`s

Each flag is `Int(re.<FLAG>.value)`, so `Re.I | Re.M` is `Int.__or__`, and a
`flags` argument is read with `an_int`. `re` itself takes a plain `int` for
its flags, so nothing is lost on the way in. `Pattern.flags()` answers an `int`
as well. `re.RegexFlag` is not mirrored: its one gain is the printed name.

## 3. `Pattern` and `Match` wrap the natives

`Pattern(Object, name="Pattern")` holds the compiled `re.Pattern`.
`Match(Object, name="Match")` holds the `re.Match` and the POOP value the
program searched, so `m.string()` answers that very value, as Python's does.
Both are `@final`, and both refuse `__new__` with `cannot create 're.Pattern'
instances`-style sentences worded by POOP; the module builds them through a
private `_of`. They print as Python's repr: `<re.Match object; span=(1, 3),
match='aa'>`, `re.compile('a+', re.IGNORECASE)`.

Python's data attributes are messages (`pattern()`, `flags()`, `groups()`,
`groupindex()`, `pos()`, `endpos()`, `lastindex()`, `lastgroup()`, `re()`,
`string()`), as `Slice.start()` and `Complex.real()` are. `m[g]` is `m.at(g)`,
POOP's spelling of `__getitem__` on every type that has one. A pattern
compares and hashes as Python's does; a match compares by identity.

`groupindex()` answers a `mappingproxy` over a `dict` of `str` to `int`.
`finditer` answers a `MatchIterator`, cloaked as `callable_iterator`, over a
generator that wraps each native match on the way out.

## 4. Arguments

A pattern is a `str`, a `bytes` or a `Pattern`; a Pattern handed to a module
function goes in as its native, so `Re.search(p, s)` works as `re.search(p, s)`
does, flags rule included. A searched string is a `str`, `bytes`, `bytearray`
or `memoryview`, unwrapped to its native. `pos` and `endpos` go through
`an_int`. A group is an `int` or a `str` (a `bool` passes as `int`, as in
Python).

`repl` is a `str`, a `bytes` or a block. A block is called with the `Match`
and must answer a `str` (a `bytes` for a bytes pattern); anything else is
refused as `#sub's block must answer a str, got an int`, where CPython would
answer `expected str instance, int found`.

`split`, `sub` and `subn` on `Re` take `maxsplit`, `count` and `flags` by
keyword only: Python 3.13 deprecated passing them by position, and the methods
on `Pattern`, which take no flags, keep Python's positional `count` and
`maxsplit`.

## 5. Refusals

Every call into `re` is wrapped as `Math`'s are: `re.PatternError` is raised as
POOP's `PatternError` mirror, and `ValueError`, `IndexError`, `TypeError` and
`OverflowError` as their mirrors, each with `re`'s sentence (ADR 38). None of
`re`'s sentences spells a call.

`PatternError` is built by `exceptions.module_mirror(re.PatternError,
"Exception")`: a `PoopExcMeta` class like the builtin mirrors, registered in
`NATIVE_TO_POOP` so `e.kind()` answers it, but kept out of `MIRRORS`, so it
is not rewritten into every program's namespace. A program reaches it as
`Re.PatternError` or `Re.error`.
