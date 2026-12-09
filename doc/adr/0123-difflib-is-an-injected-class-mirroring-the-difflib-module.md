# 123. Difflib is an injected class mirroring the difflib module

Date: 2026-12-08

## Status

Accepted

Amended by [289. A refusal spells none, a file opened as text or bytes, and a list of strs](0289-a-refusal-spells-none-a-file-opened-as-text-or-bytes-and-a-list-of-strs.md)

## Context

ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. A POOP program that suggests the word a user meant, shows what changed between two versions of a text, or measures how alike two sequences are writes the comparison by hand, and `import difflib` is refused (ADR 9).

The project owner asked for `difflib` under the rules set for `Math`: the module is a class with its constants as attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `str` and `list` have no `diff`, so the functions cannot be messages of the text or the lines. What is an attribute in Python is an attribute in POOP (ADR 115).

`difflib` is functions and classes. Several functions take a junk filter, a function `difflib` calls with each line or character. Several answer generators. `SequenceMatcher` keeps its sequences and what it computed from them in public data attributes, and `Match` is a named tuple.

## Decision

`Difflib` is injected into every program beside the other injected classes. It has no instances.

Every name in Python 3.15's `difflib.__all__` is reached through it, under that name and with `difflib`'s parameters. The functions, `get_close_matches`, `ndiff`, `restore`, `context_diff`, `unified_diff`, `diff_bytes`, `IS_CHARACTER_JUNK` and `IS_LINE_JUNK`, are messages of the class. The classes, `SequenceMatcher`, `Differ`, `HtmlDiff` and `Match`, are attributes, as `Textwrap.TextWrapper` is (ADR 104).

- Lines are a `list` or `tuple` of `str`, of `bytes` for `diff_bytes`, whose `dfunc` is `Difflib.unified_diff` or `Difflib.context_diff`.
- A junk filter is a block, called with a POOP value and read for its truth. An omitted filter is `difflib`'s default; `None` written out is no filter, as in Python. `IS_LINE_JUNK`'s `pat` is a compiled `Re` pattern.
- What Python answers as a generator is a one-shot iterator named after the message that made it, `<unified_diff>`, as `Heapq.merge` answers `<merge>`, since `generator` is a word POOP does not use.
- A `SequenceMatcher` compares a `str` character by character, or a `list` or `tuple` element by element through its elements' own `==` and hash. Its data attributes, `a`, `b`, `isjunk`, `autojunk`, `b2j`, `bjunk`, `bpopular`, `fullbcount`, `matching_blocks` and `opcodes`, are attributes, and read-only. Python lets a program assign them, but an assignment skips the caches `set_seqs` resets, so the matcher would answer for sequences it no longer holds; `set_seqs`, `set_seq1` and `set_seq2` are how a program changes them.
- A `Match` is a `tuple`, as Python's named tuple is, so `i, j, k = match` takes it apart, and `a`, `b` and `size` are read-only attributes. It prints as Python's does, `Match(a=1, b=0, size=3)`.
- A `Differ`'s `linejunk` and `charjunk` are attributes a program reads and assigns, as in Python; assigning one changes nothing a `Differ` computed.
- An `HtmlDiff` answers `make_file` and `make_table` as `str`s. Python keeps its settings private, so it has no attributes.

Refusals follow ADR 38 and ADR 94: a wrong kind in POOP's words (`#ndiff expects a as a list of str, got a str`), a wrong value in `difflib`'s own sentence raised as the mirror (`ValueError: n must be > 0: 0`).

## Consequences

- `import difflib` is answered with `import is forbidden — difflib is already in scope as Difflib, as in Difflib.get_close_matches("appel", ["apple", "ape"])`. The general sentence lists `Difflib` among the injected names.
- A program's own class named `Difflib` is refused as a shadow of an injected name.
- A program that assigned `SequenceMatcher`'s attributes in Python sends `set_seqs` in POOP.
- `tests/test_types/test_difflib.py` holds `Difflib` to `difflib.__all__` and each class to Python's methods: a name a later Python adds fails it until `Difflib` answers it.
