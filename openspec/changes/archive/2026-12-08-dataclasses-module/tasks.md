# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

## 1. Dataclasses

- [x] 1.1 Admit `@dataclass` on a class in `no_decorator` (design 4). Verify: `specs/no-decorator-validator/spec.md`'s scenarios.
- [x] 1.2 Add `poop/types/dataclasses_.py` (design 1 to 3) and the namespace in `poop/transformers/dataclasses_.py`, wired into `_registry.py`. Verify: every scenario of `specs/dataclasses-type/spec.md` holds when run with `uv run poop`.
- [x] 1.3 Name the five in `no_import`'s sentence and answer `import dataclasses` with its own sentence. Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.4 Add `tests/test_types/test_dataclasses.py`, and update `test_no_decorator.py`, `test_no_import.py`, `test_namespace.py`, `test_cloak.py` and `test_no_python_wording.py`. Verify: they pass.
- [x] 1.5 Write ADR 130. Update `README.md`, `MIGRATION.md` and `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.6 Run the gate.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
