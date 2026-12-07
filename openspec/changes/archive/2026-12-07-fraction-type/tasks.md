# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): Fraction is the fractions type`.

## 1. Fraction

- [x] 1.1 Add `poop/types/fraction.py` (design 1 to 3) and its namespace in `poop/transformers/fraction.py`, wired into `_registry.py`, `_bridge.py` and the `int` and `float` converters. Verify: every scenario of `specs/fraction-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `Fraction` in `no_import`'s sentence and answer `import fractions` with the `Fraction` sentence. Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_fraction.py` and update `test_no_import.py`, `test_namespace.py` and `test_no_python_wording.py`. Verify: they pass.
- [x] 1.4 Write ADR 98. Verify: it cites ADR 97.
- [x] 1.5 Add the *Fraction* section to `README.md`, the `fractions` section, the import row and the `Fraction` reference to `MIGRATION.md`, and the seventh name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.6 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as on `main`.
