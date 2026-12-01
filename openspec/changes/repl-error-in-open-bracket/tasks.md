# Tasks

Each group is one commit, named in its heading, and writes its tests before
its code.

"The gate" in a task below means all of these pass:

- `uv run pytest` exits 0, with its summary line read (95% coverage floor).
  The checkbox is ticked on pytest's own exit code, never on a pipe's.
- `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/`
  exit 0.

## 1. `fix(repl): a mistake inside an open bracket reads as the prompt found it`

- [ ] 1.1 Add to `tests/test_repl.py`, before touching the code: a pin of what `codeop` and a file's parse each report for `c.if_true_if_false(` over `    lambda: x print,`, sentence, line and offset; and one test per scenario the delta spec adds, each asserting the sentence, the numbered line and the caret's column. Verify: `uv run pytest tests/test_repl.py --no-cov` passes the pin, *A bracket left open with nothing after the mistake* and *A statement after a class body with no blank line*, and fails the other two on `'(' was never closed` and `'[' was never closed`.
- [ ] 1.2 Add to `tests/test_interpreter.py` the two directions of `parse_error(exc, source)` (design decision 3). Verify: the open-bracket case fails on the file's sentence and the class-body case passes.
- [ ] 1.3 Make `Interpreter.parse_error` answer the file's report unless the prompt's points further (design decision 2), and rewrite its docstring, which says the report is always the file's. Verify: the tests from 1.1 and 1.2 pass, and `uv run pytest tests/test_repl.py tests/test_interpreter.py tests/test_syntax_hints.py --no-cov` exits 0.
- [ ] 1.4 Write ADR 90 in `doc/adr/`, dated the day it is written, status Accepted, with `Amends` ADR 88 in its Status, and add the `Amended by` line to ADR 88's Status. It weighs the four alternatives of design decision 1. Verify: the file is `0090-<slug>.md` with the slug derived from its title, and `git diff doc/adr/0088-*.md` shows a change inside the Status section only.
- [ ] 1.5 Run the gate and commit group 1. Verify: the gate.

## 2. Integration

- [ ] 2.1 Build the inputs of `proposal.md`, *Why*: the programs of the two lists of `tests/test_syntax_hints.py`, every prefix of their lines, and each one-line program in the six layouts. For every input the prompt refuses, compare what `Repl.runsource` writes to stderr with what it wrote before this change. Verify: the inputs that read differently are the ones where a file's report points behind the prompt's, each now opens with the sentence `codeop` raises, and the counts are recorded in `## Result`.
- [ ] 2.2 Enter at a real prompt, through a pty, the inputs of the four scenarios the delta spec adds, and `x = 1 +`. Verify: each shows the sentence, the line and the caret its scenario quotes; and for the two inputs with an open bracket the sentence is the one Python's own console answers.
- [ ] 2.3 Run `openspec validate repl-error-in-open-bracket --strict` and the gate on the final tree. Verify: both exit 0.

## Workflow follow-up

- Archive with the `openspec-archive-change` skill (CONTRIBUTING.md, *Closing a change*), which syncs the delta into `openspec/specs/repl/spec.md`, and commit `chore(openspec): archive repl-error-in-open-bracket`.
