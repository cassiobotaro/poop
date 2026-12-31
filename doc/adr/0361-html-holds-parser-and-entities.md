# 361. Html holds parser and entities

Date: 2026-12-31

## Status

Accepted

Amends [132. Html is an injected class mirroring the html module](0132-html-is-an-injected-class-mirroring-the-html-module.md)

## Context

ADR 132 left `html.parser` and `html.entities` out: a parser fed through overridden `handle_*` methods was a decision of its own, and the entity tables answered nothing `unescape` did not already apply. A POOP program can fetch a page with `Urllib.request`, and reads it only with regular expressions, or with `ElementTree` when the page is also XML. ADR 286 closed the list of mirrored modules, and a new one enters only when the project owner asks for it. The project owner asked for both.

ADR 317 has since settled how Python's own object sends a program's object what it overrides, which is what the parser needs.

## Decision

`Html.parser` and `Html.entities` are classes held by `Html`, as `Urllib.parse` is held by `Urllib`.

- `Html.parser.HTMLParser` wraps Python's parser and is extended by the program. It sends itself the `handle_*` messages, `unknown_decl`, `reset`, `set_cdata_mode` and `clear_cdata_mode`, and an override of any of them is what runs. `reset` is sent as the parser is built, as in Python.
- `CDATA_CONTENT_ELEMENTS` and `RCDATA_CONTENT_ELEMENTS` can be written in a class body (ADR 339). `convert_charrefs`, `scripting`, `rawdata`, `lasttag`, `cdata_elem`, `lineno` and `offset` are attributes.
- `goahead`, `updatepos`, `check_for_whole_start_tag` and the `parse_*` methods are left out. Python's source marks them internal: each is handed an index into the text not read yet and answers another.
- The four tables of `Html.entities` are Python's own dicts, seen as POOP ones and not copied, since `html5` alone has over two thousand entries.

## Consequences

`import html.parser` is refused with the sentence that names `Html`.

A program that overrides `parse_starttag` or another internal method to change how a tag is read has no POOP form.

A method a later Python adds to `HTMLParser` fails `tests/test_types/test_html.py` until POOP answers it or lists it as internal.
