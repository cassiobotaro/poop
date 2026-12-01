# Tasks

Each group is one commit, named in its heading, and writes its tests before
its code.

"The gate" in a task below means all of these pass:

- `uv run pytest` exits 0, with its summary line read (95% coverage floor).
  The checkbox is ticked on pytest's own exit code, never on a pipe's.
- `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/`
  exit 0.

## 1. `fix(repl): a syntax error at the prompt points where a file's does`

- [x] 1.1 Add to `tests/test_repl.py`, before touching the code, one test per scenario of the delta spec, the caret compared with what the same text shows when run from a file (design decision 4), and move the pin of `codeop`'s report for `x.print().` there from `tests/test_syntax_hints.py`. Verify: `uv run pytest tests/test_repl.py --no-cov` fails the five scenarios whose caret moves, on the caret's line and on nothing else, and passes `x print`, `return` and the pin.
- [x] 1.2 Add to `tests/test_interpreter.py` the two cases of `parse_error(exc, source)`: a text `parse` refuses, answered with `parse`'s error, and a text it accepts, answered with the error built from `exc`. Verify: both fail on the missing parameter.
- [x] 1.3 Give `Interpreter.parse_error` the text and make the REPL pass it (design decisions 1 and 2). Verify: the tests from 1.1 and 1.2 pass, and `uv run pytest tests/test_repl.py tests/test_interpreter.py tests/test_syntax_hints.py --no-cov` exits 0.
- [x] 1.4 Write ADR 88 in `doc/adr/`, dated the day it is written, status Accepted. It weighs the three alternatives of design decision 1. Verify: the file is `0088-<slug>.md` with the slug derived from its title, and `git status --short doc/adr` shows one added file.
- [x] 1.5 Run the gate and commit group 1. Verify: the gate.

## 2. `refactor(parser): a report with no position is not read for a hint`

- [x] 2.1 In `tests/test_syntax_hints.py`, replace the two tests of the offset-0 reading with one asserting that `hinted` answers `None` for a report whose offset is 0, before touching the code. Verify: it fails on the period's sentence.
- [x] 2.2 Remove the reading from `hinted` (design decision 3). Verify: the test from 2.1 passes, and the REPL test for `x.print().` from 1.1 still passes.
- [x] 2.3 Run the gate and commit group 2. Verify: the gate.

## 3. Integration

- [x] 3.1 For every program of the two lists of `tests/test_syntax_hints.py` and the inputs `proposal.md` and the delta spec quote, compare what `Repl.runsource` writes to stderr with what the same text shows from a file. Verify: every input the prompt refuses and a file's parser refuses shows the same sentence, line and caret; the ones that differ are the inputs a file's parser accepts, and they are listed in `## Result`.
- [x] 3.2 Enter `x = 1 +`, `if x`, `x.print().` and `x = 1 + # c` at a real prompt, through a pty. Verify: each caret is where `poop -c` draws it.
- [x] 3.3 Run `openspec validate repl-syntax-error-position --strict` and the gate on the final tree. Verify: both exit 0.

## Workflow follow-up

- Archive with the `openspec-archive-change` skill (CONTRIBUTING.md, *Closing a change*), which syncs the delta into `openspec/specs/repl/spec.md`, and commit `chore(openspec): archive repl-syntax-error-position`.

## Result

- **3.1.** 228 inputs: the two lists of `tests/test_syntax_hints.py` and what
  `proposal.md` and the delta spec quote. For 221 of them `Repl.runsource`
  writes the sentence, the line and the caret the same text shows from a
  file. Two are unfinished and the prompt asks for more. Five differ, and each
  is an input a file's parser accepts: `return`, which keeps `'return' outside
  function`, and four fragments quoted in the artifacts that are valid
  programs (`x`, `p`, `2` and `#`).
- **3.2.** At a real prompt, through a pty, `x = 1 +`, `if x`, `x.print().`
  and `x = 1 + # c` each show what `poop -c` shows for the same text.
- **3.3.** `openspec validate repl-syntax-error-position --strict` is valid.
  The gate on the final tree: 7457 passed, coverage 99.92%.
- **The test count fell by one in group 2**, from 7458 to 7457: two tests of
  the offset-0 reading became one.
