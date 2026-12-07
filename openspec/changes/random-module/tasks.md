# Tasks

## 1. Random

- [x] 1.1 Add `poop/types/random_.py` with `Random` (design, decisions 1–4) and `poop/transformers/random_.py` with its `NAMESPACE`, added to `_BINDING_SOURCES`. Teach `no_import` the `random` sentence and list `Random` in the general one. Test every scenario of the `random-type` and `no-import-validator` specs, and that `Random` answers exactly the documented names of `dir(random)`. Write ADR 95 with the `adr` skill and run `unslop` on it. Update `AGENTS.md`, `README.md` (a *Random* section) and `MIGRATION.md` (the import row and a `Random` section); run every snippet added. Verify: `uv run pytest tests/test_types/test_random.py tests/test_validators/test_no_import.py tests/test_transformers/test_namespace.py tests/test_no_python_wording.py` exits 0.

## 2. Example

- [x] 2.1 Add `examples/idiomatic/dice.py`, seeded so its output is fixed, with its Smalltalk equivalent in the docstring (`Random new next`, `(1 to: 6) atRandom`). List it in `examples/README.md` and raise the count. Verify: `uv run poop examples/idiomatic/dice.py` runs and `uv run pytest tests/test_doc_counts.py tests/test_examples*.py` exits 0.

## 3. Integration

- [x] 3.1 Run the full gate: `uv run pytest` (95% floor, summary line read), `uv run ruff check`, `uv run ruff format --check`, `uv run ty check poop/ tests/`, and every example. Verify: each command exits 0.
