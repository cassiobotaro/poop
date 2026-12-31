# 132. Html is an injected class mirroring the html module

Date: 2026-12-08

## Status

Accepted

Amended by [252. A flag takes an int, as Python's do](0252-a-flag-takes-an-int-as-python-s-do.md)

Amended by [361. Html holds parser and entities](0361-html-holds-parser-and-entities.md)

## Context

ADRs 94 to 112 made a set of Python's modules injected mirrors; every other module is its own decision. A POOP program that writes a page, a fragment of one or an RSS item has no way to escape the text it puts between tags: `"<b>".replace("<", "&lt;")` by hand misses `&` and the quotes, and `import html` is refused (ADR 9).

The project owner asked for `html` under the rules set for `Math` and amended by ADR 114: the module is a class, what is an attribute in Python is an attribute in POOP, and a message lives on a POOP type only when Python has a method of that type behind it. Python's `str` has no `escape` or `unescape`, so both stay on the module.

`html.__all__` holds two functions, `escape(s, quote=True)` and `unescape(s)`. The package also holds two submodules, `html.parser`, whose `HTMLParser` is a class a program subclasses and feeds, and `html.entities`, four tables of entity names.

## Decision

`Html` is injected into every program beside the other mirrored names. It has no instances.

- `escape` and `unescape` are messages of the class, with `html`'s parameters: `Html.escape("<b>")`, `Html.escape(s, quote=False)`, `Html.unescape("&lt;b&gt;")`. Each answers a `str`.
- `quote` is a `bool`. CPython reads any value as a truth value; POOP has no truthiness, so `Html.escape("<", quote=1)` is refused, as a flag of `Json.dumps` is.
- `html.parser` and `html.entities` are left out. A parser fed through overridden `handle_*` methods is a decision of its own, and the entity tables answer nothing `unescape` does not already apply.

A wrong kind is refused in POOP's words (ADR 38): `#escape expects a str, got an int`, `#escape's quote must be a bool, got an int`. CPython's own sentence for a non-`str` is an `AttributeError` about `replace`, which names a message the program never sent.

## Consequences

- `import html`, `from html import escape` and `import html.parser` are answered with `import is forbidden — html is already in scope as Html, as in Html.escape("<b>")`. The general sentence lists `Html` among the injected names.
- A program's own class named `Html` is refused as a shadow of an injected name.
- A function a later Python adds to `html.__all__` fails `tests/test_types/test_html.py` until POOP answers it.
- A Python program that parses HTML with `html.parser.HTMLParser` has no POOP form.
