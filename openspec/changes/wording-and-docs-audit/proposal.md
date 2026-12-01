# Proposal

## Why

The exploration that produced the last two changes left a list of smaller
findings: sentences POOP shows that are CPython's, sentences of its own that
have gone stale, and documents that describe a repository that no longer
exists. None is large, and each one meets a reader at the moment something
has already gone wrong. They are gathered here as one audit, one task per
finding.

**Stale sentences and documents**

1. `no_import` says `the only names it injects (Try, With) are already in
   scope`. There are four: `Try`, `With`, `Async` and `AsyncWith`.
2. `MIGRATION.md` has three defects. A blank line drops the `x: int` row out
   of the *What has no recipe* table, so it renders as loose text. The
   `assert:` row of the `bool` table has three cells in a two-column table, so
   its behaviour is not rendered. The note under *Raise / try / except* says
   `The RaiseTransformer rewrites it to a callable`, and ADR 49 removed that
   transformer.
3. `.github/copilot-instructions.md` tells an agent to run `uv run python
   main.py`, to build validators with `make_node_validator` and to raise
   `ValidationError` from a visitor, and says `Object` is injected into
   `DEFAULT_NAMESPACE`. None of that is true now, and `AGENTS.md` and
   `CONTRIBUTING.md` say the opposite.

**CPython's sentences**

4. An `int` past the decimal digit limit answers `Exceeds the limit (4300
   digits) for integer string conversion; use sys.set_int_max_str_digits() to
   increase the limit`, a remedy no program can reach, from `print`, `repr`,
   `str(...)` and a template alike. `int("9" * 5000)` answers that the text
   `is not a valid int`, which is the wrong cause, and quotes all 5000 digits.
5. `range(10**30).len()` answers `Python int too large to convert to C
   ssize_t`. `bool(range(10**30))` and `range(10**30).not_()` answer the same,
   where CPython answers `True`, and `range(10**30).at(10**31)` fails that way
   while composing its own refusal.
6. A collection mutated while `all`, `any`, `find`, `reduce`, `min` or `max`
   walks it answers `dictionary changed size during iteration`. `do` rewords
   that sentence, and the others never did.
7. `a.p = 5` on a property answers `property 'p' of 'A' object has no setter`,
   offering a setter no program can write. `a.set_attr("p", 5)` answers `A is
   a value — it holds no state of its own; only an object of a class you
   defined can be given one`, about an object of a class the program defined.
8. Calling a value that is no block answers `'int' object is not callable`.
   The commonest case is the answer of `print`: `"a".print()()`.

**The command line**

9. `poop -c 'x = 1' prog.py` runs the file and ignores `-c` in silence, where
   the other conflicting flags are usage errors.
10. `exit()` in the REPL answers `exit() is forbidden — POOP offers no
    substitute`, to someone who is looking for the way out.

## What Changes

- **`no_import` names the four injected names**, and a test derives the list
  from `DEFAULT_NAMESPACE`, so a fifth name fails it.
- **`MIGRATION.md` is repaired** in the three places above.
- **`.github/copilot-instructions.md` becomes a pointer** to `AGENTS.md` and
  `CONTRIBUTING.md`.
- **The digit limit is worded by POOP.** `an int of more than 4300 digits
  cannot be written in decimal — send it #hex`, and `int reads at most 4300
  decimal digits, got 5000`. An invalid text is quoted up to 200 characters,
  as CPython quotes it.
- **A range answers its length and its truth whatever its size**, and an index
  past the end of a huge range is refused with the sentence every other
  sequence gets. This is the one place the audit changes what a message
  answers; a new ADR, 85, records it.
- **`all`, `any`, `find`, `reduce`, `min` and `max` reword a mutation** the
  way `do` does: `dict changed while it was being iterated — finish the
  iteration before adding or removing elements`.
- **Assigning to a property** answers `A computes #p — it cannot be assigned;
  change the state it is computed from`, by either spelling.
- **Calling a value that is no block** answers `an int cannot be called — it
  is not a block`.
- **`-c` with a file is a usage error**: `-c and a file cannot be combined`.
- **In the REPL, the refusal of `exit` and `quit` names the way out**: `exit()
  is forbidden — POOP offers no substitute; Ctrl+D leaves the REPL`.

The digit limit itself stays, `exit()` stays forbidden in the REPL as in a
program, and no working program changes behaviour except one that relied on
`range(...).len()` failing past `sys.maxsize`.

## Capabilities

### New Capabilities
- `no-import-validator`: what the validator refuses and the sentence it
  answers with, including the names POOP injects.

### Modified Capabilities
- `int-type`: adds the wording of the decimal digit limit, in both directions,
  and the cap on a quoted invalid text.
- `range-type`: adds the length, the truth and the out-of-range refusal of a
  range larger than a native length.
- `collection-iterable-methods`: adds the rewording of a mutation during
  `all`, `any`, `find`, `reduce`, `min` and `max`.
- `object-type`: adds the refusal of an assignment to a property.
- `block-arity`: adds the refusal of a call on a value that is no block.
- `cli`: adds the usage error for `-c` with a file.
- `repl`: adds the hint on the refusal of `exit` and `quit`.

## Impact

- Code: `poop/validators/no_import.py`, `poop/types/_message.py`,
  `poop/transformers/int.py`, `poop/types/range.py`, `poop/types/_at.py`,
  `poop/types/_iterable_mixin.py`, `poop/types/object.py`, `poop/cli.py`,
  `poop/repl.py`.
- Tests: the test module beside each of those, `tests/test_message.py` for
  the three new shapes `poop_message` reads, and the failing programs of
  `tests/test_no_python_wording.py`.
- Docs: `MIGRATION.md`, `.github/copilot-instructions.md`,
  `doc/adr/0085-*.md`. `README.md` shows none of this and is not edited.

## Out of scope

- **Hints on syntax errors.** `1.print()` answers `invalid decimal literal`,
  `print "hi"` suggests `print(...)`, and `x.at(0) = 3` suggests `==` where
  `at_put` is meant. `ParseError` hands CPython's sentence through, so a hint
  needs a mechanism and a decision about which errors to reword. It is a
  change of its own.
- **Lifting the digit limit.** The executor could raise it for the length of a
  program, as it raises the recursion limit. The limit is CPython's behaviour
  and a program has `hex`, so only the sentence changes here.
- **Leaving the REPL on `exit`.** CPython's REPL treats `exit` as a command.
  POOP forbids the call in a program, and the REPL keeps one rule for both;
  the banner and now the refusal name Ctrl+D.
- **A mutation during `sorted`.** It copies the collection before it sends a
  key block, so nothing is walked while the block runs.
- **The conversion slots and the slots no message reaches**, left by the
  previous change for changes of their own.
- **The start-up time of the command.** It is a measurement with a design
  question behind it (the CLI's dependencies), not a wording.
