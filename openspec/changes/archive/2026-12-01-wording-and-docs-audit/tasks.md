# Tasks

One group per finding, one commit per group, named in its heading. Each group
writes its tests before its code.

"The gate" in a task below means all of these pass:

- `uv run pytest` exits 0, with its summary line read (95% coverage floor).
  The checkbox is ticked on pytest's own exit code, never on a pipe's.
- `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/`
  exit 0.

"The docs gate", for a group that touches no code, means `uv run ruff format
--check` and `uv run pytest tests/test_doc_counts.py --no-cov` exit 0.

A program added to `_FAILING` in `tests/test_no_python_wording.py` is run
there before and after the fix of its group: it must fail the sweep before and
pass it after. A program that does not fail at all proves nothing. Of the
sentences this change rewords, the sweep's patterns see only two today (the
digit limit's `sys.set_int_max_str_digits()` and `object is not callable`), so
three groups add a pattern to `_FORBIDDEN` with their program.

## 1. `fix(validators): no_import names the four injected names`

- [x] 1.1 In `tests/test_validators/test_no_import.py`, replace the assertion on `"Try, With"` with the whole sentence of `specs/no-import-validator/spec.md`, and add a test that the names in it are the keys of `DEFAULT_NAMESPACE` that do not start with `_poop_`. Verify: `uv run pytest tests/test_validators/test_no_import.py --no-cov` fails both on the sentence naming two names.
- [x] 1.2 Name the four in `poop/validators/no_import.py`. Verify: the tests from 1.1 pass, and `uv run pytest tests/test_repl.py -k "explain" --no-cov` exits 0.
- [x] 1.3 Run the gate and commit group 1. Verify: the gate.

## 2. `docs(migration): repair two tables and a stale note`

- [x] 2.1 In `MIGRATION.md`: remove the blank line that separates the `x: int` row from the *What has no recipe* table; turn the `assert:` row of the `bool` table into a sentence under the table; rewrite the note under *Raise / try / except* to say `raise_` is a message every exception class answers, with no transformer named. Verify: `git grep -n "RaiseTransformer" -- MIGRATION.md` is empty, every table row in the two tables has as many cells as its header, and the program `Try(lambda: ValueError.raise_("x")).except_(ValueError, lambda e: e.message().print()).run()` prints `x` with `uv run poop -c`.
- [x] 2.2 Run the docs gate and commit group 2. Verify: the docs gate.

## 3. `docs(github): the Copilot instructions point at AGENTS.md`

- [x] 3.1 Replace `.github/copilot-instructions.md` with a pointer to `AGENTS.md` and `CONTRIBUTING.md` (design decision 7). Verify: the file names no command, no module and no class of its own, and both links resolve from `.github/`.
- [x] 3.2 Run the docs gate and commit group 3. Verify: the docs gate.

## 4. `fix(types): the decimal digit limit is worded by POOP`

- [x] 4.1 Add tests before touching the code: the two CPython sentences pinned against real conversions in `tests/test_message.py`, with what `poop_message` answers for each; the scenarios of `specs/int-type/spec.md` in `tests/test_types/test_int.py`, through `Interpreter().run_source`. Verify: the pins pass (CPython's sentences are what the design quotes) and every scenario test fails, on `Exceeds the limit` or on a quoted text longer than 200 characters.
- [x] 4.2 Add the digit-limit pattern to `poop/types/_message.py` and word both sentences in `poop_message` (design decision 1). Verify: the writing-out scenarios pass.
- [x] 4.3 Make `_parsed` (`poop/transformers/int.py`) let the limit through and quote at most 200 characters of an invalid text (design decision 2). Verify: the remaining scenarios pass, and `uv run pytest tests/test_transformers/test_int.py tests/test_types/test_int.py --no-cov` exits 0.
- [x] 4.4 Add `(10 ** 5000).print()` to `_FAILING` in `tests/test_no_python_wording.py`. `int("9" * 5000)` is not added: its sentence today is POOP's own, wrong but naming nothing forbidden, and `tests/test_types/test_int.py` pins the new one. Verify: as the rule above the groups says.
- [x] 4.5 Run the gate and commit group 4. Verify: the gate.

## 5. `fix(types): a range answers its length and its truth whatever its size`

- [x] 5.1 Add the scenarios of `specs/range-type/spec.md` to `tests/test_types/test_range.py` before touching the code, and list every `len(` applied to a `Range` or to its native range with `git grep -n "len(" -- poop/types/range.py poop/types/_at.py`. Verify: every scenario test fails with `OverflowError`, and the listing is kept for 5.2.
- [x] 5.2 Count a range by arithmetic on its bounds in `Range.len`, give `Range` a `__bool__` that asks the native range, and make `no_element_at` count a range the same way (design decision 3). Verify: the scenarios pass, each site listed in 5.1 is either changed or shown to be reached only by a range that fits a native length, and `uv run pytest tests/test_types/test_range.py tests/test_types/test_at.py --no-cov` exits 0.
- [x] 5.3 In `tests/test_no_python_wording.py`, add a pattern to `_FORBIDDEN` for CPython's C vocabulary (`ssize_t`, `Python int`) and `range(10**30).at(10**31)` to `_FAILING`. Verify: as the rule above the groups says, and the whole sweep still passes with the new pattern.
- [x] 5.4 Write ADR 85 in `doc/adr/`, dated the day it is written, status Accepted: a range counts itself, so `len()` answers for a range of any size. It weighs the alternative of design decision 3 and says `__len__` still raises past `sys.maxsize`. Verify: the file is `0085-<slug>.md` with the slug derived from its title, and `git status --short doc/adr` shows one added file.
- [x] 5.5 In `MIGRATION.md`, the `range` table, say that `len()` answers for a range of any size. Verify: the row's program is run with `uv run poop -c` and prints what the row says.
- [x] 5.6 Run the gate and commit group 5. Verify: the gate.

## 6. `fix(types): every message that walks rewords a mutation`

- [x] 6.1 Add the scenarios of `specs/collection-iterable-methods/spec.md` (this change's delta) to `tests/test_types/test_iterable_mixin.py` before touching the code. Verify: each fails on `dictionary changed size during iteration` or `Set changed size during iteration`.
- [x] 6.2 Turn the rewording in `do` into a guard `all`, `any`, `find`, `reduce`, `min` and `max` enter (design decision 4). Verify: the scenarios pass, and the tests of the previous change in the same file still pass.
- [x] 6.3 In `tests/test_no_python_wording.py`, add a pattern to `_FORBIDDEN` for `changed size during iteration` and a `reduce` over a dict that grows to `_FAILING`. Verify: as the rule above the groups says, and the whole sweep still passes with the new pattern.
- [x] 6.4 Run the gate and commit group 6. Verify: the gate.

## 7. `fix(types): assigning to a property is refused in POOP's words`

- [x] 7.1 Add tests before touching the code: CPython's sentence pinned in `tests/test_message.py`, with what `poop_message` answers; the scenarios of `specs/object-type/spec.md` in `tests/test_types/test_object.py`. Verify: the pin passes and the two refusal scenarios fail, on `has no setter` and on `is a value`.
- [x] 7.2 Add the pattern and the sentence to `poop/types/_message.py`, and make `Object.set_attr` answer it for a property (design decisions 1 and 5). Verify: the scenarios pass.
- [x] 7.3 In `tests/test_no_python_wording.py`, add a pattern to `_FORBIDDEN` for `setter` and a property assignment to `_FAILING`. Verify: as the rule above the groups says, and the whole sweep still passes with the new pattern.
- [x] 7.4 Run the gate and commit group 7. Verify: the gate.

## 8. `fix(types): a call on a value that is no block is refused in POOP's words`

- [x] 8.1 Add tests before touching the code: CPython's sentence pinned in `tests/test_message.py`; the scenarios of `specs/block-arity/spec.md` in `tests/test_block_arguments.py`. Verify: the pin passes and the three refusal scenarios fail on `object is not callable`.
- [x] 8.2 Add the pattern and the sentence to `poop/types/_message.py` (design decision 1). Verify: the scenarios pass.
- [x] 8.3 Add `(1)()` to `_FAILING` in `tests/test_no_python_wording.py`. Verify: as the rule above the groups says.
- [x] 8.4 Run the gate and commit group 8. Verify: the gate.

## 9. `fix(cli): -c with a file is a usage error`

- [x] 9.1 Add the two scenarios of `specs/cli/spec.md` to `tests/test_cli.py` before touching the code. Verify: both fail, the first because the file ran.
- [x] 9.2 Refuse the pair in `main` (`poop/cli.py`) beside the two conflicts already refused (design decision 6). Verify: the scenarios pass, and `uv run pytest tests/test_cli.py --no-cov` exits 0.
- [x] 9.3 Run the gate and commit group 9. Verify: the gate.

## 10. `fix(repl): the refusal of exit names the way out`

- [x] 10.1 Add the scenarios of `specs/repl/spec.md` to `tests/test_repl.py` and, for the program scenario, to `tests/test_cli.py`, before touching the code. Verify: the two REPL scenarios fail on the sentence without the hint, and the program scenario passes.
- [x] 10.2 Append the hint in `Repl.runsource` for a `ValidationError` raised by `no_exit` (design decision 6). Verify: the scenarios pass, and `:explain exit` still prints the sentence without the hint.
- [x] 10.3 Run the gate and commit group 10. Verify: the gate.

## 11. Integration

- [x] 11.1 Run the ten findings of `proposal.md`, *Why*, end to end, one program or command each. Verify: no output holds `sys.`, `ssize_t`, `dictionary changed size`, `has no setter` or `object is not callable`, and each sentence is the one its spec scenario quotes.
- [x] 11.2 Run `openspec validate wording-and-docs-audit --strict` and the gate on the final tree. Verify: both exit 0.

## Workflow follow-up

- Archive with the `openspec-archive-change` skill (CONTRIBUTING.md, *Closing a change*), which creates `openspec/specs/no-import-validator/spec.md` and syncs the seven deltas, and commit `chore(openspec): archive wording-and-docs-audit`.
- Hints on syntax errors (`proposal.md`, *Out of scope*) are the next change.

## Result

- The ten findings were run end to end on the final tree: no output holds `sys.`, `ssize_t`, `dictionary changed size`, `has no setter` or `object is not callable`, and each sentence is the one its scenario quotes.
- `poop_message` grew past ruff's complexity limit with its sixth pattern, so the commit of group 7 split it by the class of the exception it reads. A pattern is now tried only against its own kind of exception.
- The test that a program calling `exit()` is told nothing about the REPL was written with the other `tests/test_cli.py` tests and landed in the commit of group 9, one group early. It passed before and after group 10, as task 10.1 expected.
- The wording sweep gained three patterns: CPython's C vocabulary, `changed size during iteration` and `setter`. Each was shown to fail on its program without the fix and to pass the whole sweep with it.
