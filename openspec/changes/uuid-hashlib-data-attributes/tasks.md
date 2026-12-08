# Tasks

## 1. Attributes

- [x] 1.1 Make `UUID`'s fields and `_Hash`'s `name`, `digest_size` and `block_size` read-only properties; list both classes in `test_cloak.py`'s property sweep; update the tests, ADRs 108 and 109, `README.md` and `MIGRATION.md`, and run every snippet changed. Verify: `uv run pytest tests/test_types/test_uuid.py tests/test_types/test_hashlib.py tests/test_cloak.py tests/test_no_python_wording.py` exits 0.

## 2. Integration

- [ ] 2.1 Run the full gate. Verify: `uv run pytest`, `uv run ruff check`, `uv run ruff format --check` and `uv run ty check poop/ tests/` exit 0.
