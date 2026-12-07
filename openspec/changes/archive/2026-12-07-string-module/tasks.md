# Tasks

"The gate" means `uv run ruff check && uv run ruff format --check && uv run ty check poop/ tests/ && uv run pytest` exits 0.

Group 1 is one commit, `feat(types): String mirrors the string module`.

## 1. String

- [x] 1.1 Add `poop/types/string_.py`, `poop/types/template.py` and `poop/types/formatter.py` (design 1 to 3) and the namespace in `poop/transformers/string_.py`, wired into `_registry.py`. Verify: every scenario of `specs/string-type/spec.md`, `specs/template-type/spec.md` and `specs/formatter-type/spec.md` holds when run with `uv run poop`.
- [x] 1.2 Name `String` in `no_import`'s sentence and answer `import string` with its own sentence (design 4). Verify: `specs/no-import-validator/spec.md`'s scenarios.
- [x] 1.3 Add `tests/test_types/test_string_module.py`, `tests/test_types/test_template.py` and `tests/test_types/test_formatter.py`, and update `test_no_import.py`, `test_namespace.py` and `test_no_python_wording.py`. Verify: they pass.
- [x] 1.4 Write ADR 102. Add the *String* section to `README.md`, the `string` section, the `String` reference and the import row to `MIGRATION.md`, and the eighth name to `AGENTS.md`. Verify: every snippet added prints what the doc shows.
- [x] 1.5 Run the gate and commit group 1.

## 2. Integration

- [x] 2.1 Run every program in `examples/`. Verify: each exits as before.
- [x] 2.2 Run `openspec validate string-module --strict`. Verify: exit 0.
