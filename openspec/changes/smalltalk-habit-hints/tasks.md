# Tasks

Each group is one commit, named in its heading, and writes its tests before
its code.

"The gate" in a task below means all of these pass:

- `uv run pytest` exits 0, with its summary line read (95% coverage floor).
  The checkbox is ticked on pytest's own exit code, never on a pipe's.
- `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/`
  exit 0.

`tests/test_syntax_hints.py` holds the inventory as two lists, `_HINTED` and
`_UNHINTED`. A group adds its family to the first with each sentence, its near
misses to the second, and a pin of CPython's sentence and offset for the
programs its detection reads. "Fails for the named reason" means the new
entries of `_HINTED` fail on CPython's own sentence and nothing else in the
module fails.

## 1. `feat(parser): an assignment spelled := is hinted`

- [x] 1.1 Add to `tests/test_syntax_hints.py`, before touching the code: pins for `x := 1`, `self.x := 1` and `x.at(0) := 3`; the first four scenarios of *An assignment spelled with := is hinted* in `_HINTED`, with `x := y size`, `xs[0] := 3`, `x.len() := 3` and `f(lambda: x := 1)`; and `f(x.at(0) := 3)` in `_UNHINTED`. Move `x := 1` and `f = lambda: x := 1` out of `_UNHINTED`. Verify: `uv run pytest tests/test_syntax_hints.py --no-cov` passes the pins and fails for the named reason.
- [x] 1.2 Add the family to `hinted` (design decision 2), reusing the block and answer-of-a-message sentences already in the module. Verify: the tests from 1.1 pass.
- [x] 1.3 Create `## Coming from Smalltalk` in `MIGRATION.md`, before *What has no recipe*, with its table and the `:=` row (design decision 4). Verify: `uv run poop -c 'x = 1'` exits 0 and `uv run poop -c 'x := 1'` prints the hinted sentence.
- [x] 1.4 Run the gate and commit group 1. Verify: the gate.

## 2. `feat(parser): a caret is answered with return`

- [x] 2.1 Add to `tests/test_syntax_hints.py`, before touching the code: pins for `^ x` and for a method whose body is `^ self.x`; the first two scenarios of *A caret that answers is hinted* in `_HINTED`, with `^x`; and `x = ^ y` in `_UNHINTED`. Verify: the pins pass and the module fails for the named reason.
- [x] 2.2 Add the family to `hinted`. Verify: the tests from 2.1 pass.
- [x] 2.3 Add the `^` row to the `MIGRATION.md` table, for a method and for a block. Verify: a class whose method ends in `return self.x`, run with `uv run poop -c`, answers the value.
- [x] 2.4 Run the gate and commit group 2. Verify: the gate.

## 3. `feat(parser): a block in brackets is answered with lambda`

- [x] 3.1 Add to `tests/test_syntax_hints.py`, before touching the code: a pin for `[ :x | x + 1 ]`; the first three scenarios of *A block written in brackets is hinted* in `_HINTED`, with `[:x | x + 1]` and `x = [ :a | a ]`; and `f([ : ])` and `[ x print ]` in `_UNHINTED`. Verify: the pin passes and the module fails for the named reason.
- [x] 3.2 Add the family to `hinted`. Verify: the tests from 3.1 pass.
- [x] 3.3 Add the block row to the `MIGRATION.md` table. Verify: `uv run poop -c '[1, 2].do(lambda x: x.print())'` prints `1` and `2`.
- [x] 3.4 Run the gate and commit group 3. Verify: the gate.

## 4. `feat(parser): a character literal is hinted`

- [x] 4.1 Add to `tests/test_syntax_hints.py`, before touching the code: a pin for `x = $a`; the first scenario of *A character literal is hinted* in `_HINTED`, with `f($a)` and `x = $1`; and `x = $ ` in `_UNHINTED`. Verify: the pin passes and the module fails for the named reason.
- [x] 4.2 Add the family to `hinted`. Verify: the tests from 4.1 pass.
- [x] 4.3 Add the `$a` row to the `MIGRATION.md` table. Verify: `uv run poop -c "'a'.print()"` prints `a`.
- [x] 4.4 Run the gate and commit group 4. Verify: the gate.

## 5. `feat(parser): a period that closes a statement is hinted`

- [x] 5.1 Add to `tests/test_syntax_hints.py`, before touching the code: a pin for `x.print().`; the two scenarios of *A period that closes a statement is hinted* in `_HINTED`, with `x = (1).`; and `x..` in `_UNHINTED`. Verify: the pin passes and the module fails for the named reason.
- [x] 5.2 Add the family to `hinted`. Verify: the tests from 5.1 pass.
- [x] 5.3 Add the period row to the `MIGRATION.md` table, with the note that `x = 1.` parses as a float and gets no hint. Verify: a file holding the lines `x = 1.` and `x.print()`, run with `uv run poop`, prints `1.0`.
- [x] 5.4 Run the gate and commit group 5. Verify: the gate.

## 6. `feat(parser): a message written without its dot is hinted`

- [ ] 6.1 Add to `tests/test_syntax_hints.py`, before touching the code: pins for `x print` and `x at: 0`, and for `f(x print)` as the comma sentence at the first name; the ten scenarios of *A message written without its dot is hinted, conditionally* in `_HINTED`, with `x print.`, `'hi' print`, `f(x) print`, `x isNil ifTrue: [ 1 ]`, `xs do: [ :a :b | a ]`, `xs inject: 0 into: lambda a, b: a + b`, `return x size` and `retrun x`; and in `_UNHINTED` the four scenarios added to *Every other syntax error keeps CPython's sentence*, with `x not`, `x.print() y.print()`, `class Foo Bar:` over a `pass` body and `x 'a'`. Move `x print` and `x at: 0` out of `_UNHINTED`. Verify: the pins pass and the module fails for the named reason.
- [ ] 6.2 Add the family to `hinted`, last in the order, with the spelling read from `SMALLTALK_SELECTORS` (design decisions 2 and 3). Add a test that the spelling for `xs size` is the table's row, so a row renamed in `poop/types/_selectors.py` fails here. Verify: the tests from 6.1 pass; `uv run python -c "import poop.parser"` and `uv run python -c "import poop.types._selectors"` both exit 0; and `uv run pytest tests/test_no_local_imports.py --no-cov` exits 0.
- [ ] 6.3 Write ADR 87 in `doc/adr/`, dated the day it is written, status Accepted, with `Amends` ADR 86 in its Status, and add the `Amended by` line to ADR 86's Status. It weighs the three alternatives of design decision 1. Verify: the file is `0087-<slug>.md` with the slug derived from its title, and `git diff doc/adr/0086-*.md` shows a change inside the Status section only.
- [ ] 6.4 Add the unary and keyword rows to the `MIGRATION.md` table, with the note that the hint is given outside brackets only. Verify: each replacement in the table is run with `uv run poop -c` and does what its row says.
- [ ] 6.5 Run the gate and commit group 6. Verify: the gate.

## 7. Integration

- [ ] 7.1 Run one program of each of the six families from a file, with `-c`, through standard input and at the REPL's prompt. Verify: the twenty-four outputs hold the sentence its scenario quotes, with the source line and a caret; where the REPL reads a line as unfinished and asks for more, that is recorded in `## Result` and is not a failure.
- [ ] 7.2 Collect every program quoted in `proposal.md`, `design.md` and the delta spec, run each through `Interpreter().transform_source` and compare with the two lists of `tests/test_syntax_hints.py`. Verify: every program that fails to parse is in exactly one of the two lists, and no program of `_HINTED` from before this change reads differently.
- [ ] 7.3 Run `openspec validate smalltalk-habit-hints --strict` and the gate on the final tree. Verify: both exit 0.

## Workflow follow-up

- Archive with the `openspec-archive-change` skill (CONTRIBUTING.md, *Closing a change*), which syncs the delta into `openspec/specs/syntax-error-hints/spec.md`, and commit `chore(openspec): archive smalltalk-habit-hints`.
