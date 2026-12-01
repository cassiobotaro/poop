# Tasks

Each group is one commit, named in its heading, and carries its own tests,
docs and ADR. Group 2 is one commit for four slots because they share one
table, one adapter and one ADR, and a split would put ADR 84 ahead of the
code between two of them.

"The gate" in a task below means all of these pass:

- `uv run pytest` exits 0, with its summary line read (95% coverage floor).
  The checkbox is ticked on pytest's own exit code, never on a pipe's.
- `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/`
  exit 0.

A program added to `_FAILING` in `tests/test_no_python_wording.py` is run
there before and after the fix of its group: it must fail the sweep before and
pass it after. A program that does not fail at all proves nothing.

## 1. `fix(types): CPython names a program's class as POOP names it`

- [x] 1.1 Add tests to `tests/test_types/test_meta.py` before touching the code: a class built from a namespace whose `__module__` is `__poop__` carries `__main__` and its bare name as qualified name; the three unhashable scenarios and the class-state scenario of `specs/protocol-slots/spec.md`, *A refusal names a program's class as POOP names it*, run through `Interpreter().run_source`. List every reader of a built class's `__module__` with `git grep -n "__module__" -- poop tests`. Verify: `uv run pytest tests/test_types/test_meta.py --no-cov` fails the new tests on `'__poop__.A'` and passes the class-state one, and the grep shows no reader of `"__poop__"` on a built class.
- [x] 1.2 In `PoopMeta.__new__`, build a program's class with `__module__` set to `__main__` and `__qualname__` set to its name (design decision 3). Rewrite the comments and docstrings in `poop/types/meta.py` that say a program's class carries `__poop__`, for the code as it now stands. Verify: the tests from 1.1 pass, and `uv run pytest tests/test_types/test_meta.py tests/test_cloak.py --no-cov` exits 0.
- [x] 1.3 Add the unhashable set-element program to `_FAILING` in `tests/test_no_python_wording.py`. Verify: with 1.2 reverted in the working tree the sweep fails on it, naming `a banned dunder` for `__poop__`, and with 1.2 in place `uv run pytest tests/test_no_python_wording.py --no-cov` exits 0.
- [x] 1.4 Write ADR 83 in `doc/adr/`, dated the day it is written, status Accepted: a program's class carries `__main__` once built. It weighs the three alternatives of design decision 3. Verify: the file is `0083-<slug>.md` with the slug derived from its title, and `git status --short doc/adr` shows one added file.
- [x] 1.5 Run the gate and commit group 1. Verify: the gate, and `git show --stat HEAD` lists `poop/types/meta.py`, the two test files and the ADR.

## 2. `feat(types): format and index join the adapted protocol slots`

- [x] 2.1 Add tests before touching the code, one per scenario of the first four requirements of `specs/protocol-slots/spec.md`: the format and index scenarios and the two refusals in `tests/test_types/test_meta.py`, beside the tests of the five slots already adapted; `Object.format` no longer hiding a refusal in `tests/test_types/test_object.py`; the `at` scenario in `tests/test_types/test_at.py`. Verify: `uv run pytest tests/test_types/test_meta.py tests/test_types/test_object.py tests/test_types/test_at.py --no-cov` fails each new test, on a sentence naming `__format__`, `__index__`, `__iter__` or `__len__`, on `takes no format spec` or on `expects an int index`, and passes the scenario of a class without the slot.
- [x] 2.2 Adapt `__format__`: the method receives the spec as a `Str` and its `Str` answer is unwrapped; a wrong answer reads `A's format must be a str, got an int`. Verify: the two format scenarios that go through a template pass.
- [x] 2.3 Let a refusal through at the two format catch sites (design decision 2): `Object.format` routes its `TypeError` through `_template_refusal`, and `_template_refusal` returns an unmatched `TypeError` unchanged. Verify: the remaining format scenarios pass, and `uv run pytest tests -k "format" --no-cov` exits 0.
- [x] 2.4 Adapt `__index__`: an `Int` or a `Boolean` answer reaches CPython as an exact `int`; a wrong answer reads `A's index must be an int, got a str`. Verify: the index scenarios other than `at` pass, and the `Boolean` scenario raises no warning under `-W error` (`uv run pytest tests/test_types/test_meta.py -k "index" -W error --no-cov`).
- [x] 2.5 Make the lookup guard in `poop/types/_at.py` reword a native `TypeError` only. Verify: the `at` scenario passes, and `uv run pytest tests/test_types/test_at.py --no-cov` exits 0.
- [x] 2.6 Check `__iter__`'s answer at the adapter: an answer whose class has no `__next__` reads `A's iteration must be an iterator, got a list — send it #iter`, the hint added only when the answer understands `iter`. Verify: the three iterator scenarios pass.
- [x] 2.7 Refuse a negative `__len__` with `A's length must not be negative, got -1`, as a `ValueError`. Verify: the length scenario passes.
- [x] 2.8 Add four programs to `_FAILING` in `tests/test_no_python_wording.py`: `__format__` answering `5` through a template, `__index__` answering `"x"` through `range`, `__iter__` answering `5` through `list`, and `__len__` answering `-1` through `len`. Verify: as the rule above the groups says, with 2.2 to 2.7 reverted and then in place.
- [x] 2.9 Write ADR 84 in `doc/adr/`, dated the day it is written, status Accepted, amending ADR 52: `__format__` and `__index__` join the adapted slots, and a wrong iterator and a negative length are refused by role. It weighs the alternative of design decision 1. Link the two records the way ADR 81 and ADR 34 are linked. Verify: the file is `0084-<slug>.md`, and `git diff doc/adr/0052-*.md` shows a change in its Status section only.
- [x] 2.10 Add a table to `MIGRATION.md`, under *Type reference* → `object`, of the protocol slots a class may define: `__str__`, `__repr__`, `__bool__`, `__hash__`, `__len__`, `__format__`, `__index__` and `__iter__`, each with what it must answer and what asks it. Verify: one program per row is run with `uv run poop -c` and answers what the row says.
- [x] 2.11 Run the gate and commit group 2. Verify: the gate, and `git show --stat HEAD` lists no file outside `poop/types/`, `tests/`, `MIGRATION.md` and `doc/adr/`.

## 3. `fix(types): a property read off the class is refused as an instance message`

- [x] 3.1 Add tests to `tests/test_message_descriptors.py` before touching the code, one per scenario of `specs/method-blocks/spec.md`. Verify: `uv run pytest tests/test_message_descriptors.py --no-cov` fails the written read, the subclass read, the reflective read and the `dir` scenario, and passes the instance read and the rebinding.
- [x] 3.2 Make `instance_only` (`poop/types/_descriptor.py`) answer `True` for a `property`, and the test in `PoopMeta.__getattribute__` recognise one (design decision 4). Rewrite the two docstrings that list `property` among the entries that keep answering class-side. Verify: every scenario from 3.1 but the reflective read passes.
- [x] 3.3 Make `_reflected` answer a property's getter. Verify: the reflective-read scenario passes, and an async property read through `get_attr` on the class answers a block whose call answers a `coroutine` (one more test in `tests/test_async_methods.py`).
- [x] 3.4 In `MIGRATION.md`, *The class side*, add one row: a method or a property read off the class is refused, with the sentence. Verify: the row's program is run with `uv run poop -c` and prints the sentence.
- [x] 3.5 Run the gate and commit group 3. Verify: the gate.

## 4. `feat(validators): __mro_entries__ and __await__ cannot be defined`

- [x] 4.1 Add the two names to the refused table of `tests/test_validators/test_no_dunder_def.py` with their sentences, before touching the validator. Verify: `uv run pytest tests/test_validators/test_no_dunder_def.py --no-cov` fails on the two names only.
- [x] 4.2 Add the two rows to `_REFUSED` in `poop/validators/no_dunder_def.py` (design decision 5). Verify: the tests from 4.1 pass, and `uv run pytest tests/test_repl.py -k "explain" --no-cov` exits 0, which covers ADR 56's rule that `:explain` reaches every message a validator composes.
- [x] 4.3 In `MIGRATION.md`, *Banned constructs*, add `__mro_entries__` to the row of creation dunders and a row for `__await__`. Verify: `uv run poop --validators-only -c` on a class body defining each prints the sentence the row gives, and `uv run pytest tests/test_doc_counts.py --no-cov` exits 0.
- [x] 4.4 Run the gate and commit group 4. Verify: the gate.

## 5. Integration

- [x] 5.1 Run the six findings of `proposal.md`, *Why*, end to end with `uv run poop -c`, one program each. Verify: no output holds `__poop__`, a dunder name, `'property' object` or `Task got bad yield`, and each sentence is the one its spec scenario quotes.
- [x] 5.2 Time a class-attribute read on `main` and on the final tree: a program that sets `A.count = 1` and reads `A.count` 200,000 times inside a `do`, best of nine runs interleaved, each run started inside its own checkout. Verify: both numbers are written under a `## Result` heading at the end of this file.
- [x] 5.3 Run `openspec validate protocol-slot-leaks --strict` and the gate on the final tree. Verify: both exit 0.

## Workflow follow-up

- Archive with the `openspec-archive-change` skill (CONTRIBUTING.md, *Closing a change*), which creates `openspec/specs/protocol-slots/spec.md` and syncs the two deltas, and commit `chore(openspec): archive protocol-slot-leaks`.
- The conversion slots and the slots no message reaches (`proposal.md`, *Out of scope*) are each a change of their own; the setter sentence goes into the wording audit.

## Result

- One class-attribute read on a program's class (`A.count`), in process, best of 15 with `timeit`, three rounds: 715, 719 and 731 ns on `5a723152`, the commit this change started from, and 743, 749 and 755 ns on the final tree (`e2b4a16f`). The read costs about 25 ns more, 3%.
- The program task 5.2 names, run whole with `python -m poop -c`, could not show that difference. Three rounds on a machine with a load average of 2 gave 1393, 1443 and 1410 ms on `main`, 1530, 1481 and 1452 ms on `5a723152`, and 1487, 1521 and 1428 ms on the final tree: the rounds of one tree differ by more than the trees do. `main` is two changes behind, so `5a723152` is the baseline that isolates this change.
- The ADRs were renumbered in the order they are written: the naming decision is ADR 83 and the adapted slots ADR 84 (`9fce927a`).
- `proposal.md` said a native spec fails on `spec.upper()`. A native `str` answers `upper`; the send that fails is `spec.print()`, and the proposal, the ADR and the docstring say so now.
- No library wrapper writes `__format__`, so the sweep in `tests/test_types/test_meta.py` that checks no wrapper's slot is adapted is empty for it, and the test names that exception instead of asserting an owner.
- `tests/test_validators/test_no_dunder_def.py` listed `__format__` as harmless. It moved to the legal slots, with `__index__`, in the commit of group 4.
