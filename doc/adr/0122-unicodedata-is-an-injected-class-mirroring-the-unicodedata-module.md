# 122. Unicodedata is an injected class mirroring the unicodedata module

Date: 2026-12-08

## Status

Accepted

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. A POOP program that compares accented text, names a character or asks for its category cannot read the Unicode database, and `import unicodedata` is refused (ADR 9).

The project owner asked for `unicodedata` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `str` has no `normalize` or `category`, so the functions cannot be messages of the text. What is an attribute in Python is an attribute in POOP (ADR 115).

Two things do not fit `Math`'s shape. `unicodedata` has a function called `name`, and every POOP class answers `name()` with its own name, through a class-side descriptor that wins over anything the class defines. And `unicodedata` holds an object, `ucd_3_2_0`, of a class, `UCD`, that answers the same functions against Unicode 3.2.0. Python 3.15 also adds `iter_graphemes`, which answers `Segment` objects.

## Decision

`Unicodedata` is injected into every program beside the other injected classes. It has no instances.

Every public function of Python 3.15's `unicodedata` is a message of the class, under that name and with `unicodedata`'s parameters. `unidata_version`, `ucd_3_2_0` and `UCD` are attributes.

`Unicodedata.name` answers two messages. Sent with no argument it answers `Unicodedata`, as every class's `name()` does; sent a character, with an optional default, it is `unicodedata.name`. Python's `unicodedata.name` takes at least one argument, so the two never meet. The class's metaclass, a subclass of `PoopMeta`, holds that one class-side message.

`UCD` is the class of `ucd_3_2_0`. It answers the fourteen functions Python's `UCD` answers, and `unidata_version` is a read-only attribute. Python refuses to make a `UCD`, and so does POOP.

`iter_graphemes` answers a one-shot iterator named after CPython's class, `GraphemeBreakIterator`, of `Segment`s. A segment's `start` and `end` are read-only attributes, it prints as the cluster's text, as `str(segment)` does in Python, and its `repr` is Python's, `<Segment 0:2>`.

A character argument is a `str` of one character, as in Python. `decimal`, `digit`, `numeric` and `name` answer the default they are given, `None` included, where the character has no such value, and raise `unicodedata`'s `ValueError` when none was given.

Refusals follow ADR 38 and ADR 94: a wrong kind in POOP's words (`#category expects a str of one character, got a str of length 2`), where CPython's sentence names a call; a wrong value in `unicodedata`'s own sentence raised as the mirror (`ValueError: no such name`, `KeyError: undefined character name 'NOPE'`).

## Consequences

- `import unicodedata` is answered with `import is forbidden — unicodedata is already in scope as Unicodedata, as in Unicodedata.name("é")`. The general sentence lists `Unicodedata` among the injected names.
- A program's own class named `Unicodedata` is refused as a shadow of an injected name.
- `Unicodedata.name()` is the one class-side `name` that also takes arguments.
- `unicodedata` has no `__all__`, so `tests/test_types/test_unicodedata.py` holds `Unicodedata` and `UCD` to the public names Python's have: a function a later Python adds fails it until POOP answers it.
