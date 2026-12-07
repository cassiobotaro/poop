# Tasks

Group 1 is one commit, `feat(types): a block of N parameters receives the elements of one N-tuple`.
Group 2 is one commit, `feat(types): Smalltalk's paired walks name a two-argument block`.
Group 3 is one commit, `docs(examples): pairs are taken apart by the block`.

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. The spread

- [ ] 1.1 Add one test per scenario of `specs/block-arity/spec.md` to `tests/test_types/test_block.py`. Verify: the three spread scenarios and the chain scenario fail before the fix with `block expects 2 arguments, got 1`; the other three pass.
- [ ] 1.2 Add `_spread` and the call outside the `except` in `Block.__call__` (design decision 1). Verify: the tests from 1.1 pass.
- [ ] 1.3 Write ADR 91, dated 2026-12-07, status Accepted. Verify: `git status --short doc/adr` shows one added file.
- [ ] 1.4 Rewrite the `enumerate` / `zip` recipe in `MIGRATION.md` and add a row to the *Blocks* table. Verify: each snippet runs with `uv run poop -c`.
- [ ] 1.5 Run the gate and commit group 1.

## 2. The hints

- [ ] 2.1 Change the five rows of `SMALLTALK_SELECTORS` and the tests in `tests/test_types/test_does_not_understand.py` that quote them (design decision 2). Verify: the scenarios of `specs/does-not-understand/spec.md` pass.
- [ ] 2.2 Run the gate and commit group 2.

## 3. The examples

- [ ] 3.1 Rewrite the `pair.at(0)` / `pair.at(1)` reads in `examples/basics/grades.py`, `examples/idiomatic/pipeline.py` and `examples/idiomatic/roman_numerals.py` where the block can name the parts. Verify: each prints what it printed before (`uv run poop` on both trees, compared).
- [ ] 3.2 Run the gate and commit group 3.

## 4. Integration

- [ ] 4.1 Run `openspec validate block-receives-pairs --strict`. Verify: exit 0.
