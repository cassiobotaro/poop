# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. Types

- [x] 1.1 `OrderedDict` (design 1). Verify: `tests/test_types/test_ordered_dict.py`.
- [x] 1.2 `defaultdict` (design 1). Verify: `tests/test_types/test_default_dict.py`.
- [x] 1.3 `Counter` (design 2). Verify: `tests/test_types/test_counter.py`.
- [x] 1.4 `deque` and its iterator (design 1). Verify: `tests/test_types/test_deque.py`.
- [x] 1.5 `ChainMap`, and `Dict.__or__` declining it (design 1). Verify: `tests/test_types/test_chain_map.py`.
- [x] 1.6 `namedtuple` (design 3). Verify: `tests/test_types/test_named_tuple.py`.

## 2. Injection and docs

- [x] 2.1 Inject the six names and answer `import collections` (design 4). Verify: `specs/collections-type/spec.md` and `specs/no-import-validator/spec.md` hold.
- [x] 2.2 Write ADR 114. Add the *Collections* section to `README.md`, a `collections` section and type reference to `MIGRATION.md`, and the names to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 2.3 Run the gate.

## 3. Integration

- [x] 3.1 Run every program in `examples/`. Verify: each exits as before.
