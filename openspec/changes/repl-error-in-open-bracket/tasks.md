# Tasks

Each group is one commit, named in its heading, and writes its tests before
its code.

"The gate" in a task below means all of these pass:

- `uv run pytest` exits 0, with its summary line read (95% coverage floor).
  The checkbox is ticked on pytest's own exit code, never on a pipe's.
- `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/`
  exit 0.

## 1. `fix(repl): a mistake inside an open bracket reads as the prompt found it`

- [x] 1.1 Add to `tests/test_repl.py`, before touching the code: a pin of what `codeop` and a file's parse each report for `c.if_true_if_false(` over `    lambda: x print,`, sentence, line and offset; and one test per scenario the delta spec adds, each asserting the sentence, the numbered line and the caret's column. Verify: `uv run pytest tests/test_repl.py --no-cov` passes the pin, *A bracket left open with nothing after the mistake* and *A statement after a class body with no blank line*, and fails the other two on `'(' was never closed` and `'[' was never closed`.
- [x] 1.2 Add to `tests/test_interpreter.py` the two directions of `parse_error(exc, source)` (design decision 3). Verify: the open-bracket case fails on the file's sentence and the class-body case passes.
- [x] 1.3 Make `Interpreter.parse_error` answer the file's report unless the prompt's points further (design decision 2), and rewrite its docstring, which says the report is always the file's. Verify: the tests from 1.1 and 1.2 pass, and `uv run pytest tests/test_repl.py tests/test_interpreter.py tests/test_syntax_hints.py --no-cov` exits 0.
- [x] 1.4 Write ADR 90 in `doc/adr/`, dated the day it is written, status Accepted, with `Amends` ADR 88 in its Status, and add the `Amended by` line to ADR 88's Status. It weighs the four alternatives of design decision 1. Verify: the file is `0090-<slug>.md` with the slug derived from its title, and `git diff doc/adr/0088-*.md` shows a change inside the Status section only.
- [x] 1.5 Run the gate and commit group 1. Verify: the gate.

## 2. Integration

- [x] 2.1 Build the inputs of `proposal.md`, *Why*: the programs of the two lists of `tests/test_syntax_hints.py`, every prefix of their lines, and each one-line program in the six layouts. For every input the prompt refuses, compare what `Repl.runsource` writes to stderr with what it wrote before this change. Verify: the inputs that read differently are the ones where a file's report points behind the prompt's, each now opens with the sentence `codeop` raises, and the counts are recorded in `## Result`.
- [x] 2.2 Enter at a real prompt, through a pty, the inputs of the four scenarios the delta spec adds, and `x = 1 +`. Verify: each shows the sentence, the line and the caret its scenario quotes; and for the two inputs with an open bracket the sentence is the one Python's own console answers.
- [x] 2.3 Run `openspec validate repl-error-in-open-bracket --strict` and the gate on the final tree. Verify: both exit 0.

## Workflow follow-up

- Archive with the `openspec-archive-change` skill (CONTRIBUTING.md, *Closing a change*), which syncs the delta into `openspec/specs/repl/spec.md`, and commit `chore(openspec): archive repl-error-in-open-bracket`.

## Result

- **2.1.** The 225 programs of the two lists give 1510 inputs, and the prompt
  refuses 1467. `Repl.runsource` writes something different from before for
  55 of them. They are the 55 where a file's report points behind the
  prompt's, each opens with the sentence `codeop` raises, and 33 are hinted.
  With the 126 programs of the inventory of `dotless-message-in-brackets`
  added, the numbers are 2074 inputs, 2009 refused and 146 that read
  differently, again the ones a file's report points behind, 99 of them
  hinted. `proposal.md` counts 2141 inputs and 154: its measurement also held
  37 inputs written by hand, with their layouts, which this task does not
  name.
- **2.2.** At a real prompt, through a pty, the four inputs the delta spec
  adds and `x = 1 +` each show the sentence, the line and the caret the
  scenario quotes. For the two inputs with a mistake inside an open bracket
  the sentence is the one Python's own console answers, `invalid syntax.
  Perhaps you forgot a comma?`, and for the bracket with nothing after the
  mistake both answer `'(' was never closed`. After a class body Python's
  console answers a bare `invalid syntax`, and the REPL shows the file's
  sentence, as the scenario has it.
- **2.3.** `openspec validate repl-error-in-open-bracket --strict` is valid.
  The gate on the final tree: 7512 passed, coverage 99.92%,
  `poop/interpreter.py` at 100%.
- **The comparison reads the two `ParseError`s**, their line and column, and
  not CPython's two errors as design decision 2 lays it out. The file's
  CPython error is reachable only as the cause of its `ParseError`, behind a
  type check that never fails. A `ParseError` gives column 0 to a report with
  no position, so one that lost its position ties with one at the first
  column, and on a tie the file's report is shown, which is what comparing
  the offsets gives. 2.1 checks it: the inputs that changed are the ones
  where CPython's own positions put the file's report behind.
