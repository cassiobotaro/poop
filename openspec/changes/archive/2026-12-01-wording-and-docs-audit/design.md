# Design

## Context

See `proposal.md`, *Why*, for the ten findings. What shapes the fixes:

- `poop_message` (`poop/types/_message.py`) is the one place POOP reads
  CPython's error text. `exceptions.describe` and `Error.message()` both read
  through it, so a sentence reworded there is reworded for the report and for
  a handler. Its module docstring calls it "the fragile half" and keeps it
  small: a pattern is pinned in `tests/test_message.py` against the real
  operation, and anything unmatched passes through as CPython wrote it. It
  holds four patterns today.
- CPython has two sentences for the digit limit, run on 3.15: writing an
  `int` out gives `Exceeds the limit (4300 digits) for integer string
  conversion; use sys.set_int_max_str_digits() to increase the limit`, and
  reading one gives the same with `: value has 5000 digits` after
  `conversion`. `hex`, `oct` and `bin` are exempt: `(10 ** 5000).hex()`
  answers 4155 characters.
- An `int` is written out from many places (`print`, `repr`, `str(...)`, a
  template, a collection that shows it), none of which sees the failure
  before CPython raises it. `int(text)` is read in one, `_parsed`
  (`poop/transformers/int.py`), which answers `… is not a valid int` for any
  `ValueError`.
- `Range.len` and `Range.__len__` both call `len` on the native range, which
  fails past `sys.maxsize`. `Range` defines no `__bool__`, so its truth goes
  through `__len__`. CPython's own `range` answers `bool` and an index for a
  range of any size. `no_element_at` (`poop/types/_at.py`) counts with `len`
  too, so the refusal of an index past the end fails while it is composed.
- `do` rewords a native `RuntimeError` raised during its walk through
  `reword_if_native`. `all`, `any`, `find`, `reduce`, `min` and `max` walk the
  same `_iter_items()` without it. A lazy view and an iterator are covered by
  the cursor in `_PeekMixin`. `sorted` copies before it sends a key block.
- `Object` defines no `__setattr__`, so a plain assignment to a property fails
  inside CPython, and `set_attr` answers `_holds_no_state` for every
  `AttributeError`.
- `_source_from` (`poop/cli.py`) reads a path before `-c`, so a file wins.
  The two flag conflicts the command already refuses raise
  `typer.BadParameter`.
- The REPL reports a `PoopError` in `Repl.runsource`. A `ValidationError`
  carries the name of the validator that raised it.

## Goals / Non-Goals

**Goals:**

- Every sentence in the ten findings is POOP's, or is corrected.
- A sentence no wrapper can intercept is reworded in `poop_message`, with a
  pin; one a wrapper owns is reworded where it is raised.
- No behaviour changes except the range's length and truth.

**Non-Goals:**

- Hints on syntax errors, lifting the digit limit, leaving the REPL on `exit`
  (`proposal.md`, *Out of scope*).

## Decisions

### 1. Three more shapes in `poop_message`

Three of the findings fail inside CPython with no POOP frame to catch them:
writing out a long `int`, assigning to a property, and calling a value.
Each gets a pattern beside the four there are, and a pin in
`tests/test_message.py` that runs the real operation.

- The digit limit, both sentences with one pattern, the digit count optional:
  `an int of more than 4300 digits cannot be written in decimal — send it
  #hex` without a count, and `int reads at most 4300 decimal digits, got
  5000` with one. The limit is read out of CPython's sentence, not assumed.
- `property 'p' of 'A' object has no setter` becomes `A computes #p — it
  cannot be assigned; change the state it is computed from`.
- `'int' object is not callable` becomes `an int cannot be called — it is not
  a block`, with `article` choosing `a` or `an`.

The alternative for the first is a `try` in `Int.__str__`, `__repr__` and
`__format__`. It would miss a collection that shows the `int` through
CPython's own `repr`, and put a guard on the path of every number printed.

No ADR: ADR 44 already decides that such a sentence is reworded, and this
module is where it says the operator path's are.

### 2. `_parsed` lets the digit limit through

`_parsed` recognises the limit by the pattern decision 1 defines, imported
from `_message.py`, and re-raises it for `poop_message` to word. Any other
`ValueError` keeps `… is not a valid int`, with the text cut to 200 characters
and `…` after the closing quote when it was longer. CPython cuts at 200 too.

### 3. A range counts itself — ADR 85

ADR 85, written in the commit of this group. In one line: `Range` counts its
elements by arithmetic on its bounds, so `len()` answers an `Int` for a range
of any size, `Range.__bool__` asks the native range, which is exact, and
`no_element_at` counts a range the same way.

The alternative the ADR weighs is to keep CPython's failure and give it a POOP
sentence. CPython fails because its length is a C integer, and says so in the
sentence. POOP's `len` answers an `Int`, which has no such bound, and CPython
itself answers the truth and the last element of the same range. `__len__`
keeps raising for a range past `sys.maxsize`: that slot is CPython's, and
nothing in `poop/` needs to call it once the three sites above stop.

This is the one place the audit departs from "what CPython does", which is
why it has an ADR and the rest does not.

### 4. One guard for every message that walks

The `try` / `except RuntimeError` in `do` becomes a context manager in
`_iterable_mixin.py`, as `indexing` is in `_at.py`, and `all`, `any`, `find`,
`reduce`, `min` and `max` enter it. It costs one generator per message, not
per element. `do` keeps its inline `try`, which the previous change measured.

### 5. `set_attr` says what the assignment says

`set_attr` checks whether the name is a property of the receiver's class
before it answers `_holds_no_state`, and answers the property sentence from
the function `poop_message` uses. One sentence, two spellings, as `set_attr`
and the assignment already share `holds_no_state`.

### 6. The command line

- `main` raises `typer.BadParameter("-c and a file cannot be combined")`
  beside the two conflicts it already refuses, before anything is read.
- `Repl.runsource` reports a `ValidationError` raised by `no_exit` with `;
  Ctrl+D leaves the REPL` appended to its message, at the same position. The
  validator's sentence is unchanged, so `:explain exit` and a program keep it.

### 7. The documents

- `no_import`'s sentence lists the four names. Its test builds the expected
  list from the keys of `DEFAULT_NAMESPACE` that do not start with `_poop_`,
  in the order `AGENTS.md` gives them.
- `MIGRATION.md`: the blank line is removed; the `assert:` row becomes a
  sentence under the `bool` table; the note says `raise_` is a message every
  exception class answers.
- `.github/copilot-instructions.md` is cut to a pointer to `AGENTS.md` and
  `CONTRIBUTING.md`. Deleting it was the alternative; a tool that reads only
  that path would then get nothing.

## Risks / Trade-offs

- [CPython rewords one of the three new sentences] → The pattern stops
  matching and CPython's text passes through, as the module already promises
  for its four. The pins in `tests/test_message.py` fail on the upgrade.
- [`poop_message` rewords a program's own string that matches a pattern] →
  True of the four patterns already there. A program that raises
  `TypeError.raise_("'int' object is not callable")` reads POOP's sentence
  for it.
- [A range's `len()` and its `__len__` now disagree past `sys.maxsize`] → One
  answers and the other raises. Task 5.1 greps `poop/` for a `len(` on a
  `Range` or its native range, and ADR 85 states the split.
- [`min` and `max` on a number enter no guard] → `Int.min(other)` compares
  scalars and walks nothing; only the collection's `min` and `max` change.
- [The REPL hint reads oddly after `:explain exit`] → `:explain` prints the
  validator's own sentence, without the hint, since it explains a construct
  and is not a refusal of something typed.
