# Tasks

## 1. Re

- [ ] 1.1 Add `exceptions.module_mirror` and build `PatternError` with it. Add `poop/types/re_.py` with `Re`, `Pattern`, `Match` and `MatchIterator` (design, decisions 1–5) and `poop/transformers/re_.py` with its `NAMESPACE`, added to `_BINDING_SOURCES`. Teach `no_import` the `re` sentence and list `Re` in the general one. Test every scenario of the `re-type` and `no-import-validator` specs, and that `Re`, `Pattern` and `Match` answer exactly the documented names of `dir(re)`, `dir(re.Pattern)` and `dir(re.Match)`. Write ADR 99 with the `adr` skill and run `unslop` on it. Update `AGENTS.md`, `README.md` (an *Re* section) and `MIGRATION.md` (the import row and an `Re` section); run every snippet added. Verify: `uv run pytest tests/test_types/test_re.py tests/test_validators/test_no_import.py tests/test_transformers/test_namespace.py tests/test_no_python_wording.py` exits 0.

## 2. Example

- [ ] 2.1 Add `examples/idiomatic/log_lines.py`, which reads fields out of log lines with named groups, with its Smalltalk equivalent in the docstring (`'a+' asRegex`, `aString matchesRegex:`, `copyReplacingRegex:with:`). List it in `examples/README.md` and raise the count. Verify: `uv run poop examples/idiomatic/log_lines.py` runs and `uv run pytest tests/test_doc_counts.py tests/test_examples*.py` exits 0.

## 3. Integration

- [ ] 3.1 Run the full gate: `uv run pytest` (95% floor, summary line read), `uv run ruff check`, `uv run ruff format --check`, `uv run ty check poop/ tests/`, and every example. Verify: each command exits 0.
