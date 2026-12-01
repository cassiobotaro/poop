# Tasks

Group 1 is one commit,
`fix(types): a block's StopIteration leaves do, all, any and find as itself`.
The four methods share one cause in one module, and the ADR and the
`MIGRATION.md` note state a rule that is true only once all four hold, so
splitting the commit would leave a doc ahead of the code between two of them.

"The gate" in a task below means all of these pass:

- `uv run pytest` exits 0, with its summary line read (95% coverage floor).
  The checkbox is ticked on pytest's own exit code, never on a pipe's.
- `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/`
  exit 0.

## 1. The four messages

- [x] 1.1 Create `tests/test_types/test_iterable_mixin.py` before touching the code. It holds: a sweep that sends a block raising `StopIteration` through `do`, `all` and `any` to one receiver of each kind (`List`, `Tuple`, `Str`, `Bytes`, `Set`, `Dict`, `Range`, a `ListIterator` and a `Map` view) and through `find` to the same receivers minus `Str` and `Bytes`, whose `find` is the substring search; and one test per remaining scenario of `specs/collection-iterable-methods/spec.md` (the iterator's own sentence survives, earlier elements were visited and later ones were not, `Try` catches it, a view's own `RuntimeError` passes through `do` unreworded). Add two tests that `all` and `any` still read a non-`Boolean` answer by its truth (design decision 3). Verify: `uv run pytest tests/test_types/test_iterable_mixin.py --no-cov` fails on the sweep and on the other scenario tests, each with `DID NOT RAISE`, `generator raised StopIteration` or an empty capture, and passes the two truthiness tests and the view test.
- [x] 1.2 Rewrite the walk in `_IterableMixin.do` as a plain `for` loop inside the existing `try` / `except RuntimeError` (design decision 2), and rewrite the comment above it for the code as it now stands. Verify: the `do` rows of the sweep and the `do` scenario tests from 1.1 pass, and the mutation tests that name `changed while it was being iterated` still pass (`uv run pytest tests -k "mutat or changed" --no-cov`, 32 tests today).
- [x] 1.3 Rewrite `all` and `any` as loops that answer at the first deciding element. Verify: their rows of the sweep and both truthiness tests pass.
- [x] 1.4 Rewrite `find` as a loop that answers the first matching element, or the default after it. Verify: its rows of the sweep pass, and the four `find` scenarios already in `openspec/specs/collection-iterable-methods/spec.md` still hold (`uv run pytest tests -k "find" --no-cov`, 59 tests today plus the new ones).
- [x] 1.5 Add `"i = [].iter()\n[1, 2, 3].find(lambda v: i.next())"` to the failing programs in `tests/test_no_python_wording.py`, beside the `map` and `filter` programs it sits with. Verify: `uv run pytest tests/test_no_python_wording.py --no-cov` passes. The program is known to bite: before 1.4 it answers `RuntimeError: generator raised StopIteration`, as `proposal.md` records.
- [x] 1.6 Write ADR 82 in `doc/adr/`, dated 2026-11-30, status Accepted: a block's `StopIteration` leaves an eager message as itself, and only the lazy views reword it. It weighs the alternative in design decision 1, names the eager messages the rule covers, and says ADR 23 and ADR 30 stay in force for the views. Verify: the file is `0082-<slug>.md` with the slug derived from its title, `git grep -n "Date: 2026-11-30" doc/adr` lists it, and no accepted ADR is edited (`git status --short doc/adr` shows one added file).
- [x] 1.7 Add a note under the *Collection methods* table in `MIGRATION.md` stating the rule for both families: the eager messages let a block's `StopIteration` leave as itself, and a `Map` or `Filter` answers `RuntimeError: a block ran off the end of an iterator — ask #has_next before #next` when walked. Verify: each snippet the note carries is run with `uv run poop -c` and prints what the note says.
- [x] 1.8 Run the gate and commit group 1. Verify: the gate, and `git show --stat HEAD` lists `poop/types/_iterable_mixin.py`, the two test files, `MIGRATION.md` and the ADR, and nothing else.

## 2. Integration

- [x] 2.1 Run the program from `proposal.md`, *Why*, end to end. Verify: its three lines (`e = [].iter()`, `[1, 2, 3].do(lambda x: e.next())`, `"after".print()`), run with `uv run poop -c`, print `poop: StopIteration: list_iterator is exhausted — send #next with a default, or ask #has_next`, quotes line 2, does not print `after`, and exits 4.
- [x] 2.2 Run `uv run python openspec/changes/block-stop-iteration/bench_walk.py` and time `range(200000).do(lambda i: i + 1)` with `uv run poop -c` on the final tree and on `main`. Verify: both sets of numbers are written under a `## Result` heading at the end of this file, and `loop` is still the middle row of the three.
- [x] 2.3 Run `openspec validate block-stop-iteration --strict` and the gate on the final tree. Verify: both exit 0.

## Workflow follow-up

- Archive with the `openspec-archive-change` skill (CONTRIBUTING.md, *Closing a change*), which syncs the delta into `openspec/specs/collection-iterable-methods/spec.md`, and commit `chore(openspec): archive block-stop-iteration`.
- The mutation wording in `all`, `any`, `find` and `reduce` (`proposal.md`, *Out of scope*) goes into the wording audit as one of its findings.

## Result

- `bench_walk.py` on the final tree (`92c9cc5e`), best of seven: `drain` 463 ns per element, `loop` 501, `guarded` 603. `loop` is the middle row, as when the change was designed (452, 485, 575 in that session).
- `range(200000).do(lambda i: i + 1)` run with `python -m poop -c`, best of nine with the runs interleaved, each started inside its own checkout: 1027.6 ms on `main` (`e8a599e7`), 1034.9 ms on the final tree. That is 7 ms over 200,000 elements, about 36 ns per element and 0.7% of the program.
- Task 1.5 as proposed named the program `i = [1].iter()` / `[1, 2, 3].find(lambda v: i.next())`, which fails on neither tree: the first answer, `1`, is a match and `find` returns it. The program committed uses `i = [].iter()`. Run without the fix, it fails `test_no_failure_names_a_forbidden_construct` with `RuntimeError: generator raised StopIteration`, naming `a generator`.
