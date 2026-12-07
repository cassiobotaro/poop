# Tasks

## 1. Itertools

- [x] 1.1 Add `poop/types/itertools_.py` with `Itertools` and its twenty iterator classes (design, decisions 1–4) and `poop/transformers/itertools_.py` with its `NAMESPACE`, added to `_BINDING_SOURCES`. Teach `no_import` the `itertools` sentence and list `Itertools` in the general one. Test every scenario of the `itertools-type` and `no-import-validator` specs, and that `Itertools` answers exactly the public names of `dir(itertools)`. Write ADR 105 with the `adr` skill. Update `AGENTS.md`, `README.md` (an *Itertools* section) and `MIGRATION.md` (the import row and an `Itertools` section); run every snippet added. Verify: `uv run pytest tests/test_types/test_itertools.py tests/test_validators/test_no_import.py tests/test_transformers/test_namespace.py tests/test_no_python_wording.py tests/test_iterator_protocol.py` exits 0.

## 2. Integration

- [x] 2.1 Run the full gate: `uv run pytest` (95% floor, summary line read), `uv run ruff check`, `uv run ruff format --check`, `uv run ty check poop/ tests/`, and every example. Verify: each command exits 0.
