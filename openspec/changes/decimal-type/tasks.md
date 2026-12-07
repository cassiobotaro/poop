# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Decimal is decimal's type and module`.

## 1. Decimal

- [ ] 1.1 Add `poop/types/decimal_signals.py`, `decimal_context.py` and `decimal_.py` (design 1 to 6), `build_mirror` in `exceptions.py`, the namespace in `poop/transformers/decimal_.py` wired into `_registry.py`, `Decimal` in `_bridge.py` and in the `int` and `float` converters. Verify: every scenario of `specs/decimal-type/spec.md` holds when run with `uv run poop`.
- [ ] 1.2 Name `Decimal` in `no_import`'s sentence and answer `import decimal` with the `Decimal` sentence. Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [ ] 1.3 Add `tests/test_types/test_decimal.py`, and update `test_no_import.py`, `test_namespace.py`, `test_cloak.py` (the `Context` attributes) and `test_no_python_wording.py` (samples, exemption). Verify: they pass.
- [ ] 1.4 Write ADR 97. Verify: it names the alternatives the owner weighed.
- [ ] 1.5 Add the *Decimal* section to `README.md`, the `decimal` section, the import row and the `Decimal` reference to `MIGRATION.md`, and the sixth name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [ ] 1.6 Run the gate and commit group 1.

## 2. Integration

- [ ] 2.1 Run every program in `examples/`. Verify: each exits as on `main`.
