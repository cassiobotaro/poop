# Tasks

Group 1 is one commit, `fix(types): reduce names the start value when the block is written alone`.

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. The refusal

- [x] 1.1 Add a test to `tests/test_block_arguments.py` beside `test_reduce_names_the_initial_value_it_is_missing` for each scenario of `specs/collection-iterable-methods/spec.md`. Verify: the lone-block test fails before the fix with `#reduce expects a block, got nothing`.
- [x] 1.2 Add the branch in `_IterableMixin.reduce` (design decision 1). Verify: the new tests and `uv run pytest tests -k reduce --no-cov` pass.
- [x] 1.3 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run `uv run poop -c '[1, 2].reduce(lambda a, b: a + b)'`. Verify: it prints the new sentence and exits 4.
- [x] 2.2 Run `openspec validate reduce-block-in-start-slot --strict`. Verify: exit 0.
