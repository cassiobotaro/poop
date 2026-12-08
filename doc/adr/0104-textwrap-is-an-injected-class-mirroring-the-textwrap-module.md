# 104. Textwrap is an injected class mirroring the textwrap module

Date: 2026-12-07

## Status

Accepted

Amended by [115. A Python attribute is an attribute](0115-a-python-attribute-is-an-attribute.md)

## Context

ADRs 94, 95, 96, 99 and 100 made `Math`, `Random`, `Statistics`, `Re` and `Json` injected classes mirroring Python's `math`, `random`, `statistics`, `re` and `json`; every other module is its own decision. A POOP program that wants to wrap a paragraph, shorten a line or indent a block of text writes it by hand, and `import textwrap` is refused (ADR 9).

The project owner asked for `textwrap` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `str` has no `wrap`, `fill`, `shorten`, `dedent` or `indent`, so the functions cannot be messages of the text.

`textwrap` holds five functions and one class, `TextWrapper`, whose thirteen settings are attributes a Python program reads and may reassign between calls.

## Decision

`Textwrap` is injected into every program beside `Try`, `With`, `Async`, `AsyncWith`, `Math`, `Random`, `Statistics`, `Json`, `Re` and `Decimal`. It has no instances.

Every name in Python 3.15's `textwrap.__all__` is reachable on it under that name:

- `wrap`, `fill`, `shorten`, `dedent` and `indent` are messages of the class, with `textwrap`'s parameters: `Textwrap.fill(text, width=40)`. `wrap`, `fill` and `shorten` take `TextWrapper`'s settings as keywords, as Python's take `**kwargs`; `shorten` refuses `max_lines`, as Python's does.
- Each answers `textwrap`'s value as a POOP value: `wrap` a `list` of `str`s, the rest a `str`.
- `indent`'s `predicate` is a block that receives each line, as Python's function does.
- `Textwrap.TextWrapper` is a POOP class: `Textwrap.TextWrapper(width=20, max_lines=2)`, with Python's parameters. `wrap` and `fill` are its messages, and its thirteen settings are messages (`w.width()`), as every POOP value's fields are (`range(3).start()`).
- A `TextWrapper`'s settings are fixed when it is made. `w.width = 40` is refused as `range(3).start = 1` is; a different setting is a new wrapper. A setting that is both a message and an assignable attribute would be neither: assigning `w.width` would replace the message `w.width()` with an `int`.

Refusals follow ADR 38 and ADR 94: a wrong kind in POOP's words (`#wrap expects a str, got an int`, `#fill has no setting named tab_size`), a wrong value in `textwrap`'s own sentence raised as the `ValueError` mirror (`invalid width 0 (must be > 0)`).

## Consequences

- POOP mirrors six stdlib modules. ADR 9's ban on `import` stands for the rest, and each other module is its own decision.
- `import textwrap` is answered with `import is forbidden — textwrap is already in scope as Textwrap, as in Textwrap.fill("some text", width=40)`. The general sentence lists `Textwrap` among the injected names.
- A program's own class named `Textwrap` is refused as a shadow of an injected name.
- A name a later Python adds to `textwrap.__all__`, or a setting it adds to `TextWrapper`, fails `tests/test_types/test_textwrap.py` until POOP answers it.
- A Python program that reconfigures one `TextWrapper` between calls builds a new one per configuration in POOP.
