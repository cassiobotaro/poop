# Tasks

Each group is one commit, named in its heading, and writes its tests before
its code.

"The gate" in a task below means all of these pass:

- `uv run pytest` exits 0, with its summary line read (95% coverage floor).
  The checkbox is ticked on pytest's own exit code, never on a pipe's.
- `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/`
  exit 0.

`tests/test_syntax_hints.py` holds the inventory as two lists: the programs
that must be hinted, each with its sentence, and the programs that fail to
parse and must keep CPython's. A group adds its family to the first list and
its near misses to the second.

## 1. `refactor(repl): the explain table moves to its own module`

- [x] 1.1 Create `poop/explain.py` with the snippet table and its two functions, moved from `poop/repl.py` under public names, and import them in the REPL (design decision 2). Move the imports in `tests/test_repl.py` with them. Verify: `uv run pytest tests/test_repl.py --no-cov` exits 0 with the same number of tests as before the move, and `git grep -n "_EXPLAIN_SNIPPETS" -- poop tests` is empty.
- [x] 1.2 Give `Interpreter` an `explain(construct)` that answers the sentences its validators give for a construct, and make `:explain` print that list. Test it in `tests/test_interpreter.py`: a statement topic, a forbidden builtin, a topic with several sentences, an unknown topic, and an interpreter built with no validators. Verify: the new tests pass, and `uv run pytest tests/test_repl.py -k "explain" --no-cov` exits 0.
- [x] 1.3 Run the gate and commit group 1. Verify: the gate, and no test's expected output changed (`git diff --stat` shows no assertion edited in `tests/test_repl.py` beyond imports).

## 2. `feat(parser): a message sent to a number literal is hinted`

- [x] 2.1 Create `tests/test_syntax_hints.py` before touching the code: a pin of CPython's sentence and offset for `1.print()`; the number-literal scenarios of `specs/syntax-error-hints/spec.md` in the hinted list; and in the other list every program of the inventory that fails to parse outside the four families, among them `x = 1abc`, `x = (1`, `f(x.y = 1)`, `f(lambda: 1, x += 1)` and `c.if_true(lambda: a.print() b.print())`. Verify: `uv run pytest tests/test_syntax_hints.py --no-cov` passes the pin and the unhinted list and fails the hinted list on `invalid decimal literal`.
- [x] 2.2 Create `poop/syntax_hints.py` with `hinted(exc, explain)` and the number-literal family, sign rule included (design decision 3). Verify: the hinted list passes, with `y = a -1.abs()` added to it as quoting `(1)`.
- [x] 2.3 Carry the hint through both parsers (design decision 4): `ParseError.from_syntax_error` takes the sentence, `parse` takes `explain`, `Interpreter` passes its own and gains `parse_error`, and the REPL calls it. Test the four ways in: a file and `-c` in `tests/test_cli.py`, standard input there too, the prompt in `tests/test_repl.py`, and the position in `tests/test_parser.py`. Verify: the two scenarios of *A hint keeps the position and reads the same however the program is run* pass, and `uv run pytest tests/test_parser.py tests/test_cli.py tests/test_repl.py tests/test_interpreter.py --no-cov` exits 0.
- [x] 2.4 Write ADR 86 in `doc/adr/`, dated the day it is written, status Accepted: hints are read off CPython's report, and a hint that speaks for a validator quotes it. It weighs the three alternatives of design decision 1 and states the rule for when CPython's sentence is kept. Verify: the file is `0086-<slug>.md` with the slug derived from its title, and `git status --short doc/adr` shows one added file.
- [x] 2.5 In `MIGRATION.md`, *Quick reference*, add the row for a message sent to a number literal. Verify: `uv run poop -c '(1).print()'` prints `1`, and `uv run poop -c '1.print()'` prints the hinted sentence.
- [x] 2.6 Run the gate and commit group 2. Verify: the gate.

## 3. `feat(parser): print and exec as statements answer their validator`

- [x] 3.1 Add to `tests/test_syntax_hints.py`, before touching the code: a pin of CPython's sentence for `print "hi"` and `exec "x"`; the two scenarios in the hinted list; and a test that an interpreter with no validators keeps CPython's sentence. Verify: the pins pass and the scenarios fail on `Did you mean`.
- [x] 3.2 Add the family to `hinted`. Verify: the tests from 3.1 pass.
- [x] 3.3 Run the gate and commit group 3. Verify: the gate.

## 4. `feat(parser): an assignment to the answer of a message names at_put`

- [x] 4.1 Add to `tests/test_syntax_hints.py`, before touching the code: a pin of CPython's two sentences; the three scenarios in the hinted list, with `d.at("k") = 1` and `x.y.at(0).z() = 1`; and `del x.at(0)` and `for x.at(0) in y: pass` in the unhinted list. Verify: the pins pass and the scenarios fail on `function call`.
- [x] 4.2 Add the family to `hinted`. Verify: the tests from 4.1 pass.
- [x] 4.3 Run the gate and commit group 4. Verify: the gate.

## 5. `feat(parser): a statement inside a block is named as one`

- [x] 5.1 Add to `tests/test_syntax_hints.py`, before touching the code: pins of CPython's sentence and offset for `lambda: return 1`, `lambda: x = 1`, `xs.do(lambda x: y = x)` and `lambda: x += 1`; the six scenarios in the hinted list, with one case for each statement keyword that has an `:explain` topic, a nested `lambda: lambda: return 1` and `f(lambda: g(a, b) += 1)`; and `f(lambda: 1, return 2)` in the unhinted list. Verify: the pins pass and the scenarios fail on `invalid syntax`, `cannot assign to lambda` or `expression cannot contain assignment`.
- [x] 5.2 Add the family to `hinted`. Verify: the tests from 5.1 pass, and a test walks the statement keywords the family names and asserts each has an `:explain` topic, so a topic renamed in `poop/explain.py` fails here.
- [x] 5.3 In `MIGRATION.md`, *Control flow*, add the note that a block holds one expression, with what replaces `return`, `pass` and an assignment. Verify: each replacement in the note is run with `uv run poop -c` and does what the note says.
- [x] 5.4 Run the gate and commit group 5. Verify: the gate.

## 6. Integration

- [x] 6.1 Run one program of each family from a file, with `-c`, through standard input and at the REPL's prompt. Verify: the sixteen outputs hold the sentence its scenario quotes, each with the source line and a caret, and none holds `Did you mean`, `function call` or a bare `invalid syntax`.
- [x] 6.2 Run the prototype's whole inventory through `Interpreter().transform_source` and compare with the two lists of `tests/test_syntax_hints.py`. Verify: every program that fails to parse is in exactly one of the two lists.
- [x] 6.3 Run `openspec validate syntax-error-hints --strict` and the gate on the final tree. Verify: both exit 0.

## Workflow follow-up

- Archive with the `openspec-archive-change` skill (CONTRIBUTING.md, *Closing a change*), which creates `openspec/specs/syntax-error-hints/spec.md`, and commit `chore(openspec): archive syntax-error-hints`.
- Smalltalk habits and two expressions in one block (`proposal.md`, *Out of scope*) stay unhinted until a way to tell them from a typing mistake is found.

## Result

- One program of each family was run from a file, with `-c`, through standard input and at the REPL's prompt: sixteen outputs, each sentence four times, each with its source line and caret, and none holding `Did you mean`, `function call` or a bare `invalid syntax`.
- The prototype's inventory is 67 programs, of which 66 fail to parse. Twelve were missing from the lists of `tests/test_syntax_hints.py` after group 5, all behaving as specified; they were added, and every failing program is now in exactly one list. The lists hold 61 hinted programs and 40 unhinted ones.
- `design.md` says the assignment hint names `at_put` when the target holds `.at(`. It names it only when `at` is the message whose answer is assigned: `x.y.at(0).z() = 1` and `x.format(y.at(0)) = 1` get the general remedy.
- A statement keyword with no validator's sentence and no remedy of the hint's own (`break`, `continue`, `nonlocal`, `class`, `async`) is named and no more: `a block holds one expression, not a statement; break is one`. A forbidden statement reads the same way under an interpreter with no validators to quote.
- The line is read with its string literals blanked and its bracket depths known (`_outline`), which the design did not spell out: an operator, a comma or a parenthesis inside a string or an argument is not taken for the block's or the assignment's own.
- `lambda: x := 1` and `lambda: x: int = 1` stay unhinted, with CPython's `invalid syntax`.
