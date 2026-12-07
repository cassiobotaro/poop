# Proposal

## Why

A POOP program cannot match a regular expression. `import re` is refused
(ADR 9), and no POOP type answers one. ADRs 94 and 95 mirror `math` and
`random` and leave every other module to its own decision. The project owner
asked for `re` next, built as `Math` and `Random` are, with two rules of their
own: a module's constants are attributes, as in Python, and a POOP type answers
a message only if Python's own type has the equivalent builtin or method.

## What Changes

- **`Re` is injected into every program**, beside `Try`, `With`, `Async`,
  `AsyncWith`, `Math` and `Random`, and has no instances: `Re()` answers
  `Re has no instances — send its functions to the class, as in
  Re.search("a+", "baa")`.
- **Every function of Python 3.15's `re` module is a message of `Re`**, under
  its own name and with its own parameters: `compile`, `search`, `match`,
  `prefixmatch`, `fullmatch`, `split`, `findall`, `finditer`, `sub`, `subn`,
  `escape` and `purge`. `split`'s `maxsplit` and `sub`'s and `subn`'s `count`
  and `flags` are keyword-only, the form Python 3.13 deprecated the
  positional one in favour of.
- **The flags are attributes**, as in Python: `Re.IGNORECASE`, `Re.I`,
  `Re.MULTILINE`, `Re.M`, `Re.DOTALL`, `Re.S`, `Re.VERBOSE`, `Re.X`,
  `Re.ASCII`, `Re.A`, `Re.UNICODE`, `Re.U`, `Re.LOCALE`, `Re.L`, `Re.DEBUG`
  and `Re.NOFLAG`. Each is an `int`, so `Re.I | Re.M` combines them.
- **`Re.Pattern` and `Re.Match` are POOP types** with the methods Python's
  `re.Pattern` and `re.Match` have: a pattern answers `search`, `match`,
  `prefixmatch`, `fullmatch`, `split`, `findall`, `finditer`, `sub`, `subn`,
  `pattern()`, `flags()`, `groups()` and `groupindex()`; a match answers
  `group`, `groups`, `groupdict`, `start`, `end`, `span`, `expand`, `pos()`,
  `endpos()`, `lastindex()`, `lastgroup()`, `re()`, `string()`, and `at(g)`
  for Python's `m[g]`. Python's data attributes are messages, as `real()` and
  `imag()` are on a number. Neither can be built by a program, as in Python.
- **No match is `none`**: `Re.match("a", "b")` answers `none`, so
  `if_none`/`if_not_none` branch on it.
- **`finditer` answers a `callable_iterator`** of matches, lazy as Python's.
- **A block can be `repl`**: `Re.sub("\\d", lambda m: m.group().upper(), s)`
  hands the block a `Match` and puts the `str` it answers in place.
- **`Re.PatternError`** (and its alias `Re.error`) is the exception an invalid
  pattern raises, catchable with `Try(...).except_(Re.PatternError, ...)`. It
  is reached through `Re` only, as `re.PatternError` is reached through `re`.
- **No message on `str` or `bytes`.** Python's `str` has no regular-expression
  method, so by the owner's rule nothing is added to `Str` or `Bytes`.
- **Refusals**: a wrong kind of argument in POOP's words (`#search's string
  must be a str or a bytes-like object, got an int`); an invalid pattern in
  `re`'s own sentence, raised as `PatternError`
  (`missing ), unterminated subpattern at position 0`); a wrong value in
  `re`'s sentence raised as its mirror (`IndexError: no such group`).
- **`import re` is told where re is**: `import is forbidden — re is already
  in scope as Re, as in Re.search("a+", "baa")`. Every other import's
  sentence lists `Re` among the injected names.
- **New ADR 99.**
- **Docs**: `README.md` (a short *Re* section), `MIGRATION.md` (the import row
  and an `Re` section), `AGENTS.md` (`Re` among the injected names and the
  mirrored modules), and a new example.

## Capabilities

### New Capabilities
- `re-type`: the injected `Re` class, its constants and functions, the
  `Pattern` and `Match` types it answers, and `PatternError`.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Re`, and `import re` names `Re`.

## Impact

- Code: `poop/types/re_.py` (new), `poop/transformers/re_.py` (its
  namespace), `poop/transformers/_registry.py`, `poop/validators/no_import.py`,
  `poop/types/exceptions.py` (a mirror built outside the builtin table).
- Tests: `tests/test_types/test_re.py` (new),
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Examples: `examples/idiomatic/log_lines.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0099-*.md`.
- Runs beside the changes adding `statistics`, `decimal`, `fractions`, `json`
  and `datetime`, which touch the same lists; whichever merges later rebases
  and appends its name.

## Out of scope

- **`re.RegexFlag`.** The flags are plain `int`s, so a flag prints as its
  value (`2`), not as `re.IGNORECASE`. A flag type is its own decision.
- **`re.Scanner` and `Pattern.scanner`**, undocumented, and `Match.regs`,
  likewise.
- **`PatternError`'s `msg`, `pattern`, `pos`, `lineno` and `colno`**: a
  caught error answers `message()` and `kind()`, as every other does.
- **Any regular-expression message on `Str` or `Bytes`.**
