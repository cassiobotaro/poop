# Tasks

Each group is one commit, named in its heading, and writes its tests before
its code.

"The gate" in a task below means all of these pass:

- `uv run pytest` exits 0, with its summary line read (95% coverage floor).
  The checkbox is ticked on pytest's own exit code, never on a pipe's.
- `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/`
  exit 0.

`tests/test_syntax_hints.py` holds the inventory as two lists, `_HINTED` and
`_UNHINTED`, and pins CPython's sentences and offsets. "Fails for the named
reason" means the new entries of `_HINTED` fail on the sentence the task
names and nothing else in the module fails.

## 1. `fix(parser): a keyword selector ends at a comma`

- [ ] 1.1 Add to `_HINTED`, before touching the code: `x at: 0, y at: 1` and `t = x at: 0, y put: 1`, each with `invalid syntax — if at: is a message, write obj.at(…)`, and `x at: 0; y put: 1` with the same sentence. Verify: `uv run pytest tests/test_syntax_hints.py --no-cov` fails for the named reason, the three reading `at:at:` or `at:put:`.
- [ ] 1.2 Make `_keyword_parts` stop at the first comma or semicolon at the selector's own depth (design decision 3), and say so in its docstring. Verify: the tests from 1.1 pass and no other entry of the two lists reads differently.
- [ ] 1.3 Run the gate and commit group 1. Verify: the gate.

## 2. `refactor(parser): a name is read as a message in one place`

- [ ] 2.1 Move out of `_a_message_without_its_dot` the reading of a line split at a name, which answers the selector as the reader wrote it and its spelling in POOP, or nothing, into a function the family calls. The family keeps the test of CPython's sentence and the wording of the hint. No test is edited. Verify: `uv run pytest tests/test_syntax_hints.py` passes and reports `poop/syntax_hints.py` at 100%.
- [ ] 2.2 Run the gate and commit group 2. Verify: the gate.

## 3. `feat(parser): a message without its dot is hinted inside brackets`

- [ ] 3.1 Add to `tests/test_syntax_hints.py`, before touching the code, a pin of CPython's sentence with the start and the end of its range for `f(x print)` (3 to 10), `f(x at: 0)` (3 to 7), `f(a b(1))` (3 to 9) and for `f(a` over `  b)`, which ends on line 2. Verify: the pins pass.
- [ ] 3.2 Add to `_HINTED` the first five scenarios of *A message written without its dot inside brackets is hinted after CPython's sentence* and the first five of *A name followed by a colon inside brackets is read as a keyword message*, with `f('a' print)`, `f(x.at(0) print)`, `f(x print, y)`, `f(a, b c)`, `y = (x at: 0)` and `f(x isNil ifTrue: [1])`. Move `f(x print)`, `xs.do(lambda x: x print)`, `[ x print ]` and `f(a b)` out of `_UNHINTED`, with the comments that explain them. Add to `_UNHINTED` the last three scenarios of the second requirement and, from *Every other syntax error keeps CPython's sentence*, `f(x` over `  print)`, `f(x=1 y=2)` and `class A(B C):` over a `pass` body (`[1 2 3]` is there already), with `f(a b(1))`, `f(a not b)`, `f(None print)`, `f(a b = 1)`, `{x at: 0}` and `assert f(a b)`. Verify: the module fails for the named reason, every new entry of `_HINTED` reading `invalid syntax. Perhaps you forgot a comma?`.
- [ ] 3.3 Add the family to `hinted`, after `_a_message_without_its_dot` (design decisions 2 and 4). `hinted` hands it the end of the report's range and keeps its signature. Add a test that a report with no end is not read for a hint. Update the module docstring and the comment on `_a_message_without_its_dot`, which say the hint is given outside brackets only. Verify: the tests from 3.2 pass and `poop/syntax_hints.py` is at 100%.
- [ ] 3.4 Add, beside the test of *The caret is CPython's*, one for the scenario *The caret stays under the receiver*: `f(x print)` is reported with the hinted sentence and a caret under the `x`. Verify: it passes.
- [ ] 3.5 Write ADR 89 in `doc/adr/`, dated the day it is written, status Accepted, with `Amends` ADR 87 in its Status, and add the `Amended by` line to ADR 87's Status. It weighs the four alternatives of design decision 1. Verify: the file is `0089-<slug>.md` with the slug derived from its title, and `git diff doc/adr/0087-*.md` shows a change inside the Status section only.
- [ ] 3.6 Rewrite the paragraph of `MIGRATION.md`, *Coming from Smalltalk*, that says the hint is given outside brackets only (design decision 5). Verify: `uv run poop -c 'xs = [1, 2]; xs.do(lambda x: x print)'` prints the sentence the paragraph quotes, and the same program with `x.print()` prints `1` and `2`.
- [ ] 3.7 Run the gate and commit group 3. Verify: the gate.

## 4. Integration

- [ ] 4.1 Run `xs.do(lambda x: x print)`, `xs.do(lambda x: x at: 0 put: 1)`, `f(a b)` and the three-line program of *A block on a line of its own* from a file, with `-c`, through standard input and at the REPL's prompt. Verify: the sixteen outputs hold the sentence the scenario quotes, the source line and a caret under the receiver.
- [ ] 4.2 Collect every program quoted in `proposal.md`, `design.md` and the delta spec, run each through `Interpreter().transform_source` and compare with the two lists of `tests/test_syntax_hints.py`. Verify: every program that fails to parse is in exactly one of the two lists; no program hinted before this change reads differently; and the four that left `_UNHINTED` are the ones `proposal.md` names.
- [ ] 4.3 Run `openspec validate dotless-message-in-brackets --strict` and the gate on the final tree. Verify: both exit 0.

## Workflow follow-up

- Archive with the `openspec-archive-change` skill (CONTRIBUTING.md, *Closing a change*), which syncs the delta into `openspec/specs/syntax-error-hints/spec.md`, and commit `chore(openspec): archive dotless-message-in-brackets`.
