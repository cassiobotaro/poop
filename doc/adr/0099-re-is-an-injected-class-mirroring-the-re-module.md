# 99. Re is an injected class mirroring the re module

Date: 2026-12-07

## Status

Accepted

Amended by [115. A Python attribute is an attribute](0115-a-python-attribute-is-an-attribute.md)

## Context

A POOP program cannot match a regular expression. `import re` is refused (ADR 9), and no POOP type answers one. ADRs 94, 95, 96 and 100 mirror `math`, `random`, `statistics` and `json` and leave every other module to its own decision.

The project owner asked for `re`, built as `Math` and `Random` are, under two rules. A module's constants are attributes, as in Python. A POOP type answers a message only if Python's own type has the equivalent builtin or method. Python's `str` has no regular-expression method, so `"abc".match("a")` would add a message Python does not have.

Unlike `math` and `random`, `re` answers objects of its own: `re.compile` a `re.Pattern`, a search a `re.Match` or `None`. Its flags are members of `re.RegexFlag`, an `int` subclass. An invalid pattern raises `re.PatternError`, which Python also spells `re.error`, and which derives from `Exception`, not from `ValueError`. Python 3.13 deprecated passing `maxsplit`, `count` and `flags` to `re.split`, `re.sub` and `re.subn` by position.

## Decision

`Re` is injected into every program beside `Try`, `With`, `Async`, `AsyncWith`, `Math`, `Random`, `Statistics` and `Json`. It has no instances.

Every documented function of Python 3.15's `re` is a message of `Re`, under its name and with its parameters: `compile`, `search`, `match`, `prefixmatch`, `fullmatch`, `split`, `findall`, `finditer`, `sub`, `subn`, `escape` and `purge`. `split`'s `maxsplit` and `sub`'s and `subn`'s `count` and `flags` are keyword-only, the form Python's deprecation points to.

The flags are attributes of `Re` under their long and short names (`Re.IGNORECASE`, `Re.I`, …), each an `int`, so `Re.I | Re.M` combines them. `re.RegexFlag` is not mirrored.

`Re.compile` answers a `Pattern`, and a search answers a `Match` or `none`. Both are POOP types that answer the methods of Python's `re.Pattern` and `re.Match`. Python's data attributes are messages, as they are on every POOP value (`m.pos()`, `p.flags()`), and `m[g]` is `m.at(g)`. A program cannot build either, as in Python; both are reachable as `Re.Pattern` and `Re.Match`. `finditer` answers a lazy `callable_iterator` of matches. A `repl` may be a block, which is handed the `Match` and answers the replacement text.

`Re.PatternError`, also `Re.error`, is the mirror of `re.PatternError`. It is reached only through `Re`, as Python reaches it only through `re`, and is not a name in every program as the builtin mirrors are.

Nothing is added to `Str` or `Bytes`.

Refusals follow ADR 38: a wrong kind of argument in POOP's words (`#search's string must be a str or a bytes-like object, got an int`), and a wrong value in `re`'s own sentence, raised as the mirror (`PatternError: missing ), unterminated subpattern at position 0`, `IndexError: no such group`). A block that answers no text is refused in POOP's words (`#sub's block must answer a str, got an int`).

## Consequences

- `import re` is answered with `import is forbidden — re is already in scope as Re, as in Re.search("a+", "baa")`.
- POOP mirrors five stdlib modules. ADR 9's ban on `import` stands, and each further module is its own decision.
- A flag prints as its value: `Re.IGNORECASE.print()` prints `2`, where Python prints `re.IGNORECASE`.
- An exception class can now belong to a mirrored module and live outside the builtin table. `exceptions.module_mirror` builds one.
- `re.Scanner`, `Pattern.scanner` and `Match.regs`, all undocumented, are not mirrored, and a caught `PatternError` answers `message()` and `kind()` but not Python's `pos`, `lineno` or `colno`.
- A function or method a later Python adds to `re`, `re.Pattern` or `re.Match` fails `tests/test_types/test_re.py` until POOP answers it.
