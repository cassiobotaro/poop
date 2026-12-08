# 270. Keyword is an injected class mirroring the keyword module

Date: 2026-12-08

## Status

Accepted

## Context

A POOP program that writes source, Python's or POOP's, has to know whether a word is one of the grammar's before it uses the word as a name. POOP itself asks: it spells a keyword selector with a trailing underscore, as in `pass_`. `import keyword` is refused (ADR 9), and nothing in scope answers the question.

The project owner asked for `keyword` under the rules set for `Math` (ADR 94). `keyword.__all__` holds `iskeyword` and `issoftkeyword`, which answer whether a string is a keyword or a soft keyword, and `kwlist` and `softkwlist`, the lists of each.

## Decision

`Keyword` is injected into every program beside the other injected classes. It has no instances. It is built as `String` is (ADR 102): the module's lists are attributes and its functions are messages of the class.

- `iskeyword(s)` and `issoftkeyword(s)` take a `str` and answer a `bool`.
- `kwlist` and `softkwlist` are each a `list` of `str`s, built once when POOP loads, as `Filecmp.DEFAULT_IGNORES` is (ADR 231).

Nothing of `keyword.__all__` is left out. The lists are those of the Python POOP runs on, 3.15, so `lazy` is a soft keyword.

Python answers `False` to `keyword.iskeyword(5)`, since it only looks the value up in a set, and raises `TypeError: unhashable type` for a list. POOP refuses every argument that is not a `str` in its own words, naming the message, as ADR 38 asks: `Keyword.iskeyword(5)` answers `#iskeyword expects a str, got an int`. A `bytes` is refused too, as Python's answer for it is always `False`.

## Consequences

- `import keyword` is answered with `import is forbidden — keyword is already in scope as Keyword, as in Keyword.iskeyword("class")`. The general sentence lists `Keyword` among the injected names.
- A program's own class named `Keyword` is refused as a shadow of an injected name.
- A program that changes `Keyword.kwlist`, by `append` for instance, changes it for the rest of the run, as in Python; `iskeyword` does not read the list and keeps its answer.
- `tests/test_types/test_keyword.py` holds `Keyword` to `keyword.__all__`: a name a later Python adds fails it until `Keyword` answers it.
