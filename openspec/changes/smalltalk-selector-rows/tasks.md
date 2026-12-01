# Tasks

Each group is one commit, named in its heading, and writes its tests before
its rows.

"The gate" in a task below means all of these pass:

- `uv run pytest` exits 0, with its summary line read (95% coverage floor).
  The checkbox is ticked on pytest's own exit code, never on a pipe's.
- `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/`
  exit 0.

"The list" is the parametrised `(receiver, name, hint)` list of
`tests/test_types/test_does_not_understand.py`. A group adds one entry per row
it writes, each with a receiver the row is meant for. "Fails for the named
reason" means the new entries fail on the hint the runtime gives today and
nothing else in the module fails.

The rows, and the program that proves each, are in `design.md`, decision 2.

## 1. `fix(types): Smalltalk's reject is filter_false`

- [x] 1.1 Add `reject` to the list as `Smalltalk's #reject is #filter_false here`, before touching the table. Verify: `uv run pytest tests/test_types/test_does_not_understand.py --no-cov` fails on `#filter here` and on nothing else.
- [x] 1.2 Change the row. Verify: the test from 1.1 passes, and `uv run poop -c 'list([1, 2, 3].filter_false(lambda x: x > 1)).print()'` prints `1`.
- [x] 1.3 Run the gate and commit group 1. Verify: the gate.

## 2. `feat(types): Smalltalk's enumeration and sequence selectors are mapped`

- [x] 2.1 Add the seventeen new keys of *Enumeration and sequences* to the list, before touching the table. Verify: the module fails for the named reason.
- [x] 2.2 Add the seventeen rows. In `tests/test_syntax_hints.py`, change what `xs inject: 0 into: lambda a, b: a + b` proposes to `obj.reduce(…)` (design decision 5). Verify: both modules pass with `--no-cov`.
- [x] 2.3 Add the paragraph to `MIGRATION.md`, *Coming from Smalltalk* (design decision 6). Verify: each example in it is run with `uv run poop -c` and answers what the paragraph says.
- [x] 2.4 Run the gate and commit group 2. Verify: the gate.

## 3. `feat(types): Smalltalk's dictionary selectors are mapped`

- [x] 3.1 Add the five keys of *Dictionaries* to the list, before touching the table. Verify: the module fails for the named reason.
- [x] 3.2 Add the five rows. Verify: the module passes.
- [x] 3.3 Run the gate and commit group 3. Verify: the gate.

## 4. `feat(types): Smalltalk's string selectors are mapped`

- [x] 4.1 Add the nineteen keys of *Strings* to the list, before touching the table, with `asUppercase` sent to an int as an entry that must keep `try :methods`. Verify: the module fails for the named reason.
- [x] 4.2 Add the nineteen rows. Verify: the module passes.
- [x] 4.3 Run the gate and commit group 4. Verify: the gate.

## 5. `feat(types): Smalltalk's number selectors are mapped`

- [x] 5.1 Add the seven keys of *Numbers* to the list, before touching the table. Verify: the module fails for the named reason.
- [x] 5.2 Add the seven rows. Verify: the module passes.
- [x] 5.3 Run the gate and commit group 5. Verify: the gate.

## 6. `feat(types): Smalltalk's object and class selectors are mapped`

- [x] 6.1 Add the six keys of *Every object, and classes* to the list, before touching the table, with a program's class as the receiver of `new` and `subclass`. Verify: the module fails for the named reason.
- [x] 6.2 Add the six rows. Verify: the module passes.
- [x] 6.3 Run the gate and commit group 6. Verify: the gate.

## 7. `feat(types): Smalltalk's block and exception selectors are mapped`

- [x] 7.1 Add the six keys of *Blocks and exceptions* to the list, before touching the table, with `value` sent to an int and to a dict as entries that must read as they do today. Add a block, an exception class and a caught error to the probes of the existence test (design decision 5). Verify: the module fails for the named reason.
- [x] 7.2 Add the six rows, the four for a block with `while_true` as what they need (design decision 3). Verify: the module passes.
- [x] 7.3 Run the gate and commit group 7. Verify: the gate.

## 8. Integration

- [x] 8.1 Run every program of the *Run* column of `design.md`, decision 2. Verify: each prints what its *Prints* cell shows, and the table has 99 rows.
- [x] 8.2 Send each of the 61 keys to the receiver its row is meant for, through `Interpreter().run_source`. Verify: every refusal reads `Smalltalk's #<key> is … here` with the row's spelling, and none reads `try :methods` or `did you mean`.
- [x] 8.3 Run `xs inject: 0 into: [ :a :b | a + b ]`, `Point new`, `b value: 3`, `s asUppercase` and `Object subclass: #Point` with `uv run poop -c`. Verify: the hints propose `obj.reduce(…)`, `Foo(…)`, `block(…)`, `obj.upper()` and `class Foo(Parent): …`.
- [x] 8.4 Go through the Smalltalk columns of `MIGRATION.md`'s tables once, by hand. Verify: each selector is answered by a row, is the POOP message under its own name or in snake case, or is a Python keyword at a call site; what is found otherwise is recorded in `## Result`.
- [x] 8.5 Run `openspec validate smalltalk-selector-rows --strict` and the gate on the final tree. Verify: both exit 0.

## 9. `feat(types): Smalltalk's ifFalse:ifTrue: is mapped`

Added after group 8, which found the selector unanswered at run time.

- [x] 9.1 Add `ifFalseIfTrue`, sent to `true`, to the list, before touching the table. Verify: the module fails on `try :methods` and on nothing else.
- [x] 9.2 Add the row, with its requirement in the delta spec, its line in `design.md`, decision 2, and the corrected sentence in `proposal.md`, *Out of scope*. Verify: the module passes, and `uv run poop -c 'True.ifFalseIfTrue(lambda: 1, lambda: 2)'` reads `Smalltalk's #ifFalseIfTrue is #if_false_if_true here`.
- [x] 9.3 Run group 8's checks again, the gate and `openspec validate smalltalk-selector-rows --strict`, and commit group 9. Verify: all pass.

## Workflow follow-up

- Archive with the `openspec-archive-change` skill (CONTRIBUTING.md, *Closing a change*), which syncs the delta into `openspec/specs/does-not-understand/spec.md`, and commit `chore(openspec): archive smalltalk-selector-rows`.

## Result

- **8.1.** The programs of `design.md`, decision 2, each print what their
  *Prints* cell shows: 61 when group 8 ran, 62 with group 9's. The table has
  100 rows.
- **8.2.** Each key, sent to the receiver its row is meant for, is refused
  with `Smalltalk's #<key> is … here` and the row's spelling: 61 of 61 when
  group 8 ran, 62 of 62 after group 9.
- **8.3.** The five hints propose `obj.reduce(…)`, `Foo(…)`, `block(…)`,
  `obj.upper()` and `class Foo(Parent): …`.
- **8.4.** `MIGRATION.md` pairs 33 selectors with a POOP method. Eighteen had
  a row when group 8 ran, and nineteen have one now. Six are the POOP message under their own name (`name`, `superclass`,
  `hash`, `xor`, `eqv`, `do`). Four were it in snake case
  (`doesNotUnderstand`, `ifFalseIfTrue`, `whileTrue`, `whileFalse`), which is
  what the syntax hint proposes. Five are Python keywords at a call site
  (`not`, `class`, `and`, `or`, `assert`).
- **One of the four was not answered at run time.** `true.ifFalseIfTrue(…)`
  read `bool does not understand #ifFalseIfTrue — try :methods to list its
  messages`. The close match finds `does_not_understand`, `while_true` and
  `while_false` and misses `if_false_if_true`. `proposal.md`, *Out of scope*,
  said the close match found it. Group 9 adds the row, the requirement and
  the corrected sentence, at the user's word.
- **8.5.** `openspec validate smalltalk-selector-rows --strict` is valid. The
  gate on the final tree: 7449 passed when group 8 ran and 7450 after group
  9, coverage 99.92%.
- **Before each group's rows were written**, its entries failed on the hint
  the runtime gave: 46 on `try :methods`, 14 on a close match and `reject` on
  `#filter`, the split `proposal.md` gives.
