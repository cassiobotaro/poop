# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. Attributes

- [x] 1.1 Turn the accessors listed in the proposal into `@property` getters and update the library's own callers (`Boolean`, `LinearRegression.__str__`). Verify: every scenario of `specs/python-attributes/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Make `TextWrapper`'s settings read/write properties (design 2). Verify: `specs/text-wrapper-type/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_python_attributes.py`, drop `test_no_public_member_is_a_property`, and respell the attributes in the existing tests. Verify: they pass.
- [x] 1.4 Write ADR 115 and add `Amended by` to ADRs 39, 94, 96, 98, 99, 102, 103 and 104. Respell the attributes in `README.md`, `MIGRATION.md` and the docstrings. Verify: every snippet changed prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 2.2 Validate the change's delta specs against the main specs. Verify: every MODIFIED requirement names an existing one.
