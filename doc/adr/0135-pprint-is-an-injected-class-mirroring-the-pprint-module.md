# 135. Pprint is an injected class mirroring the pprint module

Date: 2026-12-08

## Status

Accepted

Amended by [252. A flag takes an int, as Python's do](0252-a-flag-takes-an-int-as-python-s-do.md)

Amended by [334. Every mirror's object sends itself what a program overrides](0334-every-mirror-s-object-sends-itself-what-a-program-overrides.md)

## Context

ADRs 94 to 112 made a set of Python's modules injected mirrors; every other module is its own decision. A POOP program that shows a nested `dict` or a long `list` has `x.repr().print()`, which writes it on one line however long it is, and `import pprint` is refused (ADR 9).

The project owner asked for `pprint` under the rules set for `Math` and amended by ADR 114: the module is a class, what is an attribute in Python is an attribute in POOP, and a message lives on a POOP type only when Python has a method of that type behind it. `PrettyPrinter` is a POOP type. And a value must be printed as POOP's printer shows it, not as the wrapper Python sees.

`pprint.__all__` holds `pprint`, `pformat`, `pp`, `isreadable`, `isrecursive`, `saferepr` and the class `PrettyPrinter`, whose methods are `pprint`, `pformat`, `isreadable`, `isrecursive` and `format`, the hook a subclass overrides to show one object its own way. `PrettyPrinter` has no public data attributes. Every function and the class take a `stream`, the file to print to.

POOP's values do not subclass Python's natives: a POOP `list` holds its elements in a slot. Handed to `pprint` as they are, every value would be an opaque object laid out on one line, and its numbers would not take `underscore_numbers`.

## Decision

`Pprint` is injected into every program beside the other mirrored names. It has no instances, and `PrettyPrinter` is an attribute of it.

- `pprint`, `pformat`, `pp`, `isreadable`, `isrecursive` and `saferepr` are messages of the class, with `pprint`'s parameters: `Pprint.pprint(data, width=40)`. `pformat` and `saferepr` answer a `str`, `isreadable` and `isrecursive` a `bool`, `pprint` and `pp` `None`.
- `Pprint.PrettyPrinter(…)` builds a POOP `PrettyPrinter` around the native one, with its settings fixed, as Python's are once made; `pprint`, `pformat`, `isreadable` and `isrecursive` are its messages.
- Each call hands `pprint` the natives behind the program's value: a `list`, `tuple`, `dict`, `set`, `frozenset` or `frozendict` as the native container, with the same sharing and the same cycles; `None`, a `bool`, a number, a `str`, a `bytes` or a `bytearray` as the native value; and any other value as the POOP object it is, which `pprint` shows through its POOP `repr`. What a program sees is what `x.repr()` shows for every element, laid out over lines.
- A container met again inside itself is shown as `x.repr()` shows it, `[...]` or `{...}`, where `pprint` writes `<Recursion on list with id=…>`, an address POOP never shows a program.
- `stream` is kept in its place, so a call written with Python's positions means the same thing, and must be absent: a POOP program prints to the console, as `x.print()` does.
- `PrettyPrinter.format` is left out. `format` is `object`'s substitute for the builtin on every POOP value (ADR 114 keeps `object`'s messages), and a POOP class cannot hand `pprint` a native override.

The settings are refused in POOP's words: `#pformat's width must be an int, got a str`, `#pprint's compact must be a bool, got an int`. CPython's sentences for a wrong value name no message (`indent must be >= 0`), so the message is put in front: `#pformat's indent must be >= 0`.

## Consequences

- `import pprint` and `from pprint import pprint` are answered with `import is forbidden — pprint is already in scope as Pprint, as in Pprint.pprint(data, width=40)`. The general sentence lists `Pprint` among the injected names.
- A program's own class named `Pprint` is refused as a shadow of an injected name.
- A function a later Python adds to `pprint.__all__`, or a method to `PrettyPrinter`, fails `tests/test_types/test_pprint.py` until POOP answers it.
- A POOP type a later change adds as a container (`deque`, `Counter`) is shown by its POOP `repr` on one line until `_native` crosses it too.
- A Python program that pretty-prints to a file has no POOP form.
